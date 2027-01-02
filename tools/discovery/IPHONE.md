# "Send to JARVIS" on the iPhone
No server, no account, no password. Not yet tested on a phone. Steps 2 and 3 follow Apple's [Shortcuts guide](https://support.apple.com/guide/shortcuts/welcome/ios) (checked 2027-01-01); it does not document the Save File settings in step 6. An importable file is not offered: iOS only imports shortcuts signed by an Apple device.

1. Open **Shortcuts**, tap **+**, name it **Send to JARVIS**.
2. Tap **...** on the shortcut, then **Details**, turn on **Show in Share Sheet**, tap **Done**.
3. At the top of the editor, tap **Any** and leave only **Text** and **URLs** on, then **Done**. Tap **Continue** in the same box and choose **Ask For → Text**.
4. Add the action **Ask for Input**. As the question type **One line about it? (optional)**.
5. Add the action **Text**. Tap inside it, choose **Shortcut Input**, press return, then choose **Provided Input**.
6. Add the action **Save File**. Turn **Ask Where to Save** off. Tap the folder and choose **iCloud Drive → Business → AI_Projects → jarvis-private → discovery → inbox**. Leave overwriting off.
7. Add **Show Notification** with the text **Saved to JARVIS inbox**.

To send a Reel: in Instagram tap **Share**, then **Share to…**, then **Send to JARVIS**. Type a few words, or just tap **Done**. To send an idea: run the shortcut from the Home Screen and type or dictate.

The note matters: JARVIS does not download Instagram videos, so for a link it can research only what the note or the Instagram export says. The digest states that the video was not seen.

If Instagram hands over a `/share/` link instead of the post's own address, it is kept as a separate item and is not matched to the same post in the export.

"Saved" means the file is in the folder. It is read at the next `sync` on the computer.
