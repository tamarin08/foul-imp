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
