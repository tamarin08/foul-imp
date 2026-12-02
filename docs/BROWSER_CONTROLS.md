# Chrome site controls

1. In Foul Imp, open **Settings & voice → Chrome site controls**. Select and save the sites you want. Bare YouTube, www YouTube and the short-link domain are separate choices. The subdomains choice includes www and other YouTube subdomains.
2. Choose **Set up Chrome**. This copies the extension folder path and registers the packaged native bridge for your Windows account.
3. Open **chrome://extensions**, enable **Developer mode**, and choose **Load unpacked** with that folder. Pin **Foul Imp Focus** for quick access.
4. Open the extension menu, grant access to the same sites, and turn site controls on. In Foul Imp, enable enforcement and turn off Preview when ready. Strict mode with an active focus timer is the simplest way to try it.

The existing desktop policy decides whether to restrict. Pause, idle, earned leisure and release update the browser on the next poll, normally within ten seconds. The extension uses temporary main-frame redirect rules and shows an Imp page with an **Open Foul Imp** action. Already open tabs and playback can continue. The retry link opens YouTube's home page. The extension does not record tab history or store the requested URL.

The extension removes its rules on disconnect and expiry. The desktop leases expire in 45 seconds, and Chrome's 30-second alarm backs up the worker timer. Browser suspension may delay cleanup. Use the extension menu's **Turn site controls off**, or disable the extension in Chrome, for immediate recovery. **Disconnect** in Foul Imp empties the selection and removes its own current-user bridge registration. The extension files remain available for reinstall.

This build uses the unpacked extension with a fixed extension ID. The helper reads a bounded, expiring policy snapshot from the main profile's per-user folder. This replaces the named pipe in the original plan. It supports policy reads and an explicit request to open the running app. It accepts Chrome's expected extension origin and validates native messages. The helper runs without a network listener. Chrome controls extension access through the native host registration and the optional host permissions. [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging) · [Chrome session rules](https://developer.chrome.com/docs/extensions/reference/api/declarativeNetRequest/)

Chrome 120 or newer is the intended browser. The packaged bridge and generated rules have automated coverage. Opening an actual Chrome window, approving site permissions, and navigating through a real redirect remain a manual verification step. Edge and incognito behavior are outside this release's verified coverage.
