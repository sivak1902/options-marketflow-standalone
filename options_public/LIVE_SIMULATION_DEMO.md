# Shared dashboard simulation

Apply this patch to the standalone Options MarketFlow GitHub project root, replacing the matching files. Restart the existing Python launcher and open /demo (or select Live simulation).

Both routes now render options_flow.document(), including the real three-column layout, ATM/OTM or paired contract ladder, full chain, movable contract chart, order-flow animation, configurable analytics cards, sparklines and responsive CSS. The demo routes data through /simulation/ endpoints only. No broker connection, market-data entitlement or extra dependency is required.

Demo controls: Scenario (sideways, bullish, bearish, volatile), Speed (1x, 5x, 15x), Run simulation checkbox (pause/resume), Reset demo. Initial simulated history starts 30 minutes into a generated session. All displayed market observations, Greeks, OI, prices and volume are synthetic. Particle direction is estimated from simulated premium movement. Alert thresholds and module ordering reuse existing settings. Alerts need the same live observation warm-up as the main dashboard.

Validation: 53 automated tests passed, including both demo page aliases, shared navigation, JavaScript syntax, synthetic chain evolution, candle and OI history responses, and existing broker/security tests. Browser interaction test is included, but could not launch because the Chromium executable is missing in the build environment. Run python -m playwright install chromium and python browser_validation.py to perform desktop/tablet/mobile browser validation.
