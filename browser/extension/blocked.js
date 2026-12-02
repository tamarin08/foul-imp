const reason = document.querySelector('#reason');
const snapshot = (await chrome.storage.session.get('status')).status;
if (snapshot?.reason) reason.textContent = snapshot.reason;
document.querySelector('#open').addEventListener('click', async () => {
  try {
    const result = await chrome.runtime.sendMessage({command: 'open'});
    reason.textContent = result?.sent ? 'Control Room requested.' : 'Open Foul Imp from your Desktop or Start Menu.';
  } catch {
    reason.textContent = 'Open Foul Imp from your Desktop or Start Menu.';
  }
});
