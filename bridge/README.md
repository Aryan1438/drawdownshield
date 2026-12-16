# MT5 bridge (read-only)

Shows your live balance and equity to the DrawdownShield page. It runs on
your own Windows PC, reads the MT5 terminal you already have open, and never
places orders or asks for a password.

1. Open MT5 and log in yourself. Try a demo account first.
2. `pip install -r bridge/requirements.txt`
3. `python bridge/mt5_bridge.py` (add `--path "C:\...\terminal64.exe"` if you have several MT5 installs)
4. On the Dashboard or guard page, click **Fill from MT5**.

Reset values (balance and equity at 5 PM New York) are filled only if the
bridge was running at that moment. Otherwise enter them from MT5 yourself once;
the page remembers them for that account until the next 5 PM New York.
