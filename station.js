const one = s => document.querySelector(s)
const tv = one('.receiver')
const caption = one('output')
const lines = [
  'I had just got my hair to do that.',
  'I have cancelled Wednesday.',
  'This is why I asked for a shelf.',
  'You may keep the desk. I require the house.'
]
let index = 0, timer
function respond(text, state) {
  clearTimeout(timer)
  tv.className = 'receiver'
  void tv.offsetWidth
  tv.classList.add(state)
  caption.textContent = text
  timer = setTimeout(() => {
    tv.className = 'receiver'
    caption.textContent = 'Try the brown panel or the dial.'
  }, 4800)
}
one('.glass').onclick = () => respond(lines[index++ % lines.length], 'squashed')
one('.fire').onclick = () => respond('Signal cut. Mood unchanged.', 'quiet')
document.querySelectorAll('[data-touch]').forEach(b => b.onclick = () => one('.'+b.dataset.touch).click())

const pages = [
  ['Today & tomorrow','calendar',one('figure img').alt],
  ['Year planner','year','Year planner with a month keypad and event form.'],
  ['Focus','room','Control Room with the task list, focus timer and app groups.'],
  ['EZ Ban Manager','groups','Practice group in EZ Ban Manager showing a fictional game and the Enable / disable control.'],
  ['Pet & games','matinee','An invitation-only VS RPG encounter with the Imp in disguise.']
]
const articles = [...document.querySelectorAll('article')]
const keys = one('.keys')
const photo = one('figure img')
function select(n) {
  articles.forEach((a,i) => {
    a.hidden = i !== n
    keys.children[i].setAttribute('aria-pressed', i === n)
  })
  const [title,file,alt] = pages[n]
  photo.src = file+'.png'
  photo.alt = alt
  photo.parentNode.href = photo.src
  one('figcaption').textContent = title+'  ·  Enlarge ↗'
}
pages.forEach(([name],n) => {
  const key = document.createElement('button')
  key.textContent = name
  key.onclick = () => select(n)
  keys.append(key)
})
keys.hidden = false
select(0)
document.querySelectorAll('[data-page]').forEach(a => a.onclick = () => select(Number(a.dataset.page)))

const motion = one('.motion')
motion.hidden = false
motion.onclick = () => {
  const paused = one('.stage').classList.toggle('paused')
  motion.textContent = paused ? 'Resume animation' : 'Pause animation'
}

const agentKeys = one('.agent-keys')
const agentSetup = [
  ['ChatGPT Dot', 'In ChatGPT Desktop, open your dot’s profile. Under Computers, allow access to this PC. In Foul Imp, choose Copy setup message and paste it into Dot.'],
  ['Codex', 'Choose Copy MCP config. In Codex settings, add a local MCP server named foul-imp. Use the executable path as the command and mcp as its only argument. Start a fresh chat.'],
  ['Grok Bot', 'Allow local execution in Grok Bot under Settings → Computer. Choose Copy setup message in Foul Imp and paste it into your bot on this PC.'],
  ['CLI', 'Choose Copy CLI and run the copied PowerShell command on this PC. It prints the enabled tools. Open Agent CLI below for an example request.'],
  ['MCP', 'Choose Copy MCP config. Merge the foul-imp entry into your local client’s server list and reconnect. The helper uses stdio and needs no API key.']
]
for (const [name, instructions] of agentSetup) {
  const key = document.createElement('button')
  key.textContent = name
  key.onclick = () => {
    for (const other of agentKeys.children) other.setAttribute('aria-pressed', String(key === other))
    one('#agent-step').textContent = instructions
  }
  agentKeys.append(key)
}
agentKeys.firstElementChild.click()
agentKeys.hidden = false

const film = one('.cinema')
const scenes = [
  ['08.00', 'on-air', '“I’ve been here since eight. Where have you been?”', 'The Imp on a sunset desktop beside Notepad.'],
  ['08.05', 'planning', 'Two days on screen. One appointment to remember.', 'A miniature Imp beside Today and Tomorrow.'],
  ['09.00', 'room', 'The focus timer starts. “I shall supervise.”', pages[2][2]],
  ['09.03', 'groups', 'The games have been taken off the air.', pages[3][2]],
  ['17.30', 'matinee', '“I did say no games. I meant yours.”', pages[4][2]],
  ['22.00', 'on-air', '“Excellent work today. I shall give myself a raise.”', 'The Imp smiling on the desktop.']
]
let frame = 0, reelTimer
function stopFilm() {
  clearInterval(reelTimer)
  reelTimer = null
  film.classList.remove('playing')
  one('#roll').textContent = frame === scenes.length - 1 ? '▶ Replay' : '▶ Play film'
}
function project(n) {
  frame = (n + scenes.length) % scenes.length
  const [time, file, line, alt] = scenes[frame]
  const img = one('#still img')
  img.src = file + '.png'
  img.alt = alt
  one('#still').href = img.src
  one('#reel-time').textContent = time
  one('#reel-text').textContent = line
  one('#counter').textContent = '0'+(frame+1)+' / 0'+scenes.length
  film.classList.remove('cut')
  void film.offsetWidth
  film.classList.add('cut')
  if (!reelTimer || frame === scenes.length - 1) stopFilm()
}
one('#prev').onclick = () => { stopFilm(); project(frame-1) }
one('#next').onclick = () => { stopFilm(); project(frame+1) }
one('#roll').onclick = () => {
  if (reelTimer) return stopFilm()
  if (frame === scenes.length-1) project(0)
  film.classList.add('playing')
  one('#roll').textContent = 'Ⅱ Pause'
  reelTimer = setInterval(() => project(frame+1), 4800)
}
document.addEventListener('visibilitychange', () => { if (document.hidden) stopFilm() })
film.hidden = false
