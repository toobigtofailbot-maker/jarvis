# iPhone capture: two shortcuts
No server, no account, no password. Not yet tested on a phone. Steps 2 to 4 follow Apple's [Shortcuts guide](https://support.apple.com/guide/shortcuts/welcome/ios) (checked 2027-01-01); it does not document the Save File settings.

## Send to JARVIS
1. Open **Shortcuts**, tap **+**, name it **Send to JARVIS**.
2. Tap **...**, then **Details**, turn on **Show in Share Sheet**, tap **Done**.
3. At the top tap **Any**, leave only **Text** and **URLs** on, tap **Done**.
4. In the same box tap **Continue** and choose **Ask For**, then **Text**.
5. Add the action **Text**. Tap inside it and choose **Shortcut Input**.
6. Add the action **Save File**. Turn **Ask Where to Save** off. Choose **iCloud Drive → Business → AI_Projects → jarvis-private → discovery → inbox**.

## Send to JARVIS + Note
The same, with that name and two changes: before **Text**, add **Ask for Input** with the question **Note?**; in **Text**, after **Shortcut Input**, press return and choose **Provided Input**.

## Using them
In Instagram tap **Share**, then **Share to…**, then the shortcut. Where a Reel offers **Download**, save it, then in Photos tap **Share → Save to Files** and choose the **media** folder beside inbox.

A file saved here is read at the next `sync` on the computer. Nothing runs by itself yet. A `/share/` link is kept as a separate item and is not matched to the same post in the export.
