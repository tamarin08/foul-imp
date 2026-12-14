import io
import json
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date,timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from foul_imp.agent import ai_stream, call, serve, tools
from foul_imp.core import State,Engine,utcnow
from foul_imp.imp_calendar import CalendarStore,sync_tasks
from foul_imp.storage import StateStore


class LocalAgent(unittest.TestCase):
    def setUp(self):
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path=Path(folder.name)
        self.store=StateStore(self.path)
        self.state=State()

    def grant(self,read=False,add=False):
        self.state.settings.agent_read=read
        self.state.settings.agent_add=add
        self.store.save(self.state)

    def test_default_and_revocation(self):
        self.assertEqual(tools(self.path),[])
        self.grant(add=True)
        self.assertEqual([t['name'] for t in tools(self.path)],['add_task','add_event'])
        with self.assertRaises(ValueError):call(self.path,'agenda',{})
        self.grant(read=True)
        with self.assertRaises(ValueError):call(self.path,'add_task',dict(title='X'))
        self.store.path.write_text('bad')
        self.assertEqual(tools(self.path),[])

    def test_calendar_sync_and_duplicates(self):
        self.grant(True,True)
        args=dict(title='Collect parcel',day='tomorrow',time='4 PM',repeat='Weekly')
        with ThreadPoolExecutor(2) as pool:
            results=list(pool.map(lambda _:call(self.path,'add_task',args)['result'],range(2)))
        self.assertCountEqual(results,['added','already present'])
        call(self.path,'add_event',dict(title='Lunch',day='tomorrow',time='noon'))
        items=call(self.path,'agenda',{'day':'tomorrow'})['entries']
        self.assertEqual(len(items),2)
        self.assertEqual(items[1]['time'],'16:00')
        self.assertEqual(items[1]['repeat'],'Weekly')
        self.assertEqual(items[1]['day'],(date.today()+timedelta(days=1)).isoformat())
        sync_tasks(Engine(self.state),CalendarStore(self.path),utcnow())
        self.assertEqual([t.title for t in self.state.tasks],['Collect parcel'])

    def test_scope(self):
        self.grant(True,True)
        for extra in [dict(vital=True),dict(cutoff='11:00'),dict(id='123'),dict(day='yesterday'),dict(time='25:60')]:
            with self.assertRaises(ValueError):call(self.path,'add_task',dict(title='X',**extra))
        for forbidden in ['delete','complete','set_blocking','exec']:
            with self.assertRaises(ValueError):call(self.path,forbidden,{})
        with self.assertRaises(ValueError):call(self.path,'agenda',{'days':32})

    def test_stdio(self):
        self.grant(read=True)
        messages=[dict(method='initialize',id=1,params={'protocolVersion':'2025-06-18'}),
                  dict(method='notifications/initialized'),dict(method='tools/list',id=2),
                  dict(method='tools/call',id=3,params=dict(name='add_event',arguments=dict(title='No')))]
        source=io.BytesIO(b'not json\n'+b''.join(json.dumps(dict(m,jsonrpc='2.0')).encode()+b'\n' for m in messages))
        sink=io.BytesIO()
        serve(self.path,source,sink)
        error,init,listing,denied=map(json.loads,sink.getvalue().splitlines())
        self.assertEqual(error['error']['code'],-32700)
        self.assertEqual(init['result']['protocolVersion'],'2025-06-18')
        self.assertEqual([t['name'] for t in listing['result']['tools']],['agenda'])
        self.assertTrue(denied['result']['isError'])

    def test_ai_lines(self):
        self.grant(read=True, add=True)
        task = dict(tool='add_task', arguments={'title':"Café & 'tea'"})
        stream = io.BytesIO(b'invalid\n' + b''.join(
            json.dumps(dict(item, id=i), ensure_ascii=False).encode() + b'\n'
            for i, item in enumerate([task, task, dict(tool='agenda'), dict(tool='delete')])))
        sink = io.BytesIO()
        self.assertEqual(ai_stream(self.path, stream, sink), 1)
        bad, created, duplicate, agenda, denied = map(json.loads, sink.getvalue().splitlines())
        self.assertFalse(bad['ok'])
        self.assertEqual(created['result']['result'], 'added')
        self.assertEqual(duplicate['result']['result'], 'already present')
        self.assertEqual(agenda['result']['entries'][0]['title'], "Café & 'tea'")
        self.assertEqual(agenda['id'], 2)
        self.assertFalse(denied['ok'])

    def test_ai_limits_and_access(self):
        for payload in [b'{"tool":"agenda"}', b'x'*65537, b'{"tool":"add_task"}']:
            sink = io.BytesIO()
            self.assertEqual(ai_stream(self.path, io.BytesIO(payload), sink), 1)
            self.assertFalse(json.loads(sink.getvalue())['ok'])
