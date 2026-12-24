# Nova

## Host it (GitHub Pages)
Upload these files to the repo, then Settings > Pages > Deploy from a branch > `main`, `/ (root)`.
Site: https://nissan-thegoat.github.io/Nova-AI-Assistant-For-Windows---Under-Development/

Open it in Chrome or Edge, paste a free Gemini API key from https://aistudio.google.com/apikey (don't enable billing),
press Start and allow microphone and camera. The key is stored in your browser only. Never commit it.

## PC control (optional)
A website cannot control Windows by itself. With Python installed, download the repo and run:

    pip install -r requirements.txt
    python bridge.py

Paste the printed token into the page and allow local network access if the browser asks.
Commands, scripts and typing need a `y` in that terminal. Close it to disconnect.

On the free tier there are usage limits, and Google may use what you send to improve its products.
