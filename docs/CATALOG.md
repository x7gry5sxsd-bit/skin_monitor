# Каталог индикаторов (01.01.2027)
Живой: новые строки встают в «Очередь» внизу. Как считал и что из этого следует: `docs/PUPIL.md`. Условия: `step2/PREREG_PUPIL.md`, ветка `claude/step2-causes`.

**Как читать.** Хор и солисты: лучшее t из девяти проверок (свечи 1, 4, 24 часа; три срока), в скобках свеча → срок и средняя разница верхних и нижних 20% монет до издержек. Звёздочка: один знак во все годы. Девять попыток на строку, поэтому t около 2–3 здесь обычная случайность; на чужом будущем бывает не меньше. Толпа: t того, что линия говорит о сдвиге лонгов к шортам за следующие сутки (хор / солисты). Издержки такой пары около 0,8%.
**Итог один на все строки:** проверено, для денег после издержек ноль ❌ в обоих мирах. Строк 421, семей непрерывных 169. Формула: функция открытой библиотеки с обычными настройками (TA-Lib — BSD, pandas-ta-classic — MIT, finta — LGPL) или своя.

## Семьи

### Семья «WMA»: 39
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| CMO | TA-Lib: Chande Momentum Oscillator (timeperiod=14) | −1,5 (1 ч → 24 ч, −0,01%) | +2,6 (24 ч → 24 ч, +0,25%) | +29,1 / +25,5 |
| ERI.bullpower | TA-Lib: Elder Ray Index (Bull Power / Bear Power) (timeperiod=13) | −1,8 (4 ч → 4 ч, −0,01%) | +2,4 (24 ч → 24 ч, +0,24%) | +30,9 / +24,7 |
| ERI.bearpower | TA-Lib: Elder Ray Index (Bull Power / Bear Power) (timeperiod=13) | −2,2* (1 ч → 4 ч, −0,02%) | −1,5 (1 ч → 4 ч, −0,05%) | +28,0 / +24,9 |
| RSI | TA-Lib: Relative Strength Index (timeperiod=14) | −1,5 (1 ч → 24 ч, −0,01%) | +2,6 (24 ч → 24 ч, +0,25%) | +29,1 / +25,5 |
| ACCBANDS.middleband | TA-Lib: Acceleration Bands (timeperiod=20) | −2,4 (4 ч → 4 ч, −0,02%) | +1,8 (24 ч → 24 ч, +0,15%) | +30,7 / +25,5 |
| ALLIGATOR.jaw | TA-Lib: Williams Alligator (jawperiod=13, jawshift=8, teethperiod=8, teethshift=5, lipsperiod=5, lipsshift=3) | −2,7* (1 ч → 4 ч, −0,02%) | +2,0 (24 ч → 168 ч, +1,17%) | +30,6 / +25,6 |
| ALLIGATOR.teeth | TA-Lib: Williams Alligator (jawperiod=13, jawshift=8, teethperiod=8, teethshift=5, lipsperiod=5, lipsshift=3) | −2,5* (4 ч → 4 ч, −0,02%) | +1,9 (24 ч → 72 ч, +0,58%) | +35,2 / +26,5 |
| BBANDS.middleband | TA-Lib: Bollinger Bands (timeperiod=20, nbdevup=2.0, nbdevdn=2.0, matype=0) | −2,4 (4 ч → 4 ч, −0,02%) | +1,8 (24 ч → 24 ч, +0,15%) | +30,7 / +25,5 |
| DONCHIAN.middleband | TA-Lib: Donchian Channels (timeperiod=20) | −2,1 (1 ч → 4 ч, −0,02%) | +2,0 (4 ч → 24 ч, +0,22%) | +30,2 / +27,3 |
| EMA | TA-Lib: Exponential Moving Average (timeperiod=30) | −2,6* (1 ч → 4 ч, −0,02%) | +2,2 (24 ч → 24 ч, +0,21%) | +28,0 / +24,9 |
| HT_TRENDLINE | TA-Lib: Hilbert Transform - Instantaneous Trendline | −1,9 (4 ч → 4 ч, −0,01%) | +1,8 (24 ч → 168 ч, +0,93%) | +28,4 / +25,3 |
| ICHIMOKU.kijunsen | TA-Lib: Ichimoku Kinko Hyo (tenkanperiod=9, kijunperiod=26, senkoubperiod=52) | −1,8 (4 ч → 4 ч, −0,01%) | +2,1 (24 ч → 24 ч, +0,22%) | +26,8 / +26,2 |
| ICHIMOKU.senkouspana | TA-Lib: Ichimoku Kinko Hyo (tenkanperiod=9, kijunperiod=26, senkoubperiod=52) | −1,5 (4 ч → 4 ч, −0,01%) | +1,9 (24 ч → 24 ч, +0,18%) | +33,7 / +28,2 |
| KC.middleband | TA-Lib: Keltner Channels (timeperiod=20, atrperiod=10, nbdev=2.0) | −2,6 (4 ч → 4 ч, −0,02%) | +2,0 (24 ч → 24 ч, +0,19%) | +32,7 / +25,8 |
| MA | TA-Lib: Moving average (timeperiod=30, matype=0) | −2,1 (1 ч → 4 ч, −0,02%) | +2,1 (24 ч → 24 ч, +0,19%) | +26,5 / +25,0 |
| MAENV.upperband | TA-Lib: Moving Average Envelope (timeperiod=20, percentup=10.0, percentdn=10.0, matype=0) | −2,4 (4 ч → 4 ч, −0,02%) | +1,8 (24 ч → 24 ч, +0,15%) | +30,7 / +25,5 |
| MAENV.middleband | TA-Lib: Moving Average Envelope (timeperiod=20, percentup=10.0, percentdn=10.0, matype=0) | −2,4 (4 ч → 4 ч, −0,02%) | +1,8 (24 ч → 24 ч, +0,15%) | +30,7 / +25,5 |
| MAENV.lowerband | TA-Lib: Moving Average Envelope (timeperiod=20, percentup=10.0, percentdn=10.0, matype=0) | −2,4 (4 ч → 4 ч, −0,02%) | +1,8 (24 ч → 24 ч, +0,15%) | +30,7 / +25,5 |
| MAMA.fama | TA-Lib: MESA Adaptive Moving Average (fastlimit=0.5, slowlimit=0.05) | −2,1 (1 ч → 4 ч, −0,02%) | +2,3 (24 ч → 24 ч, +0,21%) | +28,7 / +24,3 |
| MCGD | TA-Lib: McGinley Dynamic (timeperiod=14) | −2,5* (1 ч → 4 ч, −0,02%) | +2,3 (4 ч → 24 ч, +0,26%) | +30,5 / +20,6 |
| SMA | TA-Lib: Simple Moving Average (timeperiod=30) | −2,1 (1 ч → 4 ч, −0,02%) | +2,1 (24 ч → 24 ч, +0,19%) | +26,5 / +25,0 |
| TRIMA | TA-Lib: Triangular Moving Average (timeperiod=30) | −1,9 (1 ч → 4 ч, −0,02%) | +2,1 (24 ч → 24 ч, +0,20%) | +26,6 / +24,7 |
| VIDYA | TA-Lib: Variable Index Dynamic Average (timeperiod=12, cmoperiod=9) | −2,3 (1 ч → 4 ч, −0,02%) | +2,0 (24 ч → 24 ч, +0,18%) | +26,6 / +23,8 |
| VWMA | TA-Lib: Volume Weighted Moving Average (timeperiod=30) | −2,2 (4 ч → 4 ч, −0,01%) | +2,9 (24 ч → 24 ч, +0,26%) | +27,8 / +23,6 |
| WMA | TA-Lib: Weighted Moving Average (timeperiod=30) | −2,7 (4 ч → 4 ч, −0,02%) | +1,7 (24 ч → 24 ч, +0,15%) | +31,5 / +25,5 |
| MEDIAN | TA-Lib: Rolling Median (timeperiod=30) | −2,0* (1 ч → 4 ч, −0,02%) | +2,1 (24 ч → 24 ч, +0,20%) | +25,8 / +24,3 |
| pta bias | pandas-ta-classic: Bias (BIAS) | −2,2 (4 ч → 4 ч, −0,01%) | +1,8 (24 ч → 24 ч, +0,16%) | +27,1 / +25,5 |
| pta hilo.HILO_13_21 | pandas-ta-classic: Gann HiLo Activator(HiLo) | −3,0* (4 ч → 4 ч, −0,03%) | +1,6 (24 ч → 168 ч, +0,88%) | +30,3 / +26,1 |
| pta quantile | pandas-ta-classic: Rolling Quantile | −2,0* (1 ч → 4 ч, −0,02%) | +2,1 (24 ч → 24 ч, +0,20%) | +25,8 / +24,3 |
| pta dsp | pandas-ta-classic: Detrended Synthetic Price (DSP) | −2,8 (4 ч → 4 ч, −0,02%) | +1,6 (24 ч → 24 ч, +0,12%) | +35,3 / +26,1 |
| pta ichimoku.IKS_26 | pandas-ta-classic: Ichimoku Kinkō Hyō (ichimoku) | −1,8 (4 ч → 4 ч, −0,01%) | +2,2 (24 ч → 24 ч, +0,20%) | +26,8 / +26,2 |
| pta mmar.MMAR_15 | pandas-ta-classic: Madrid Moving Average Ribbon (MMAR) | −2,5 (4 ч → 4 ч, −0,02%) | +1,7 (24 ч → 24 ч, +0,13%) | +35,2 / +26,2 |
| pta mmar.MMAR_20 | pandas-ta-classic: Madrid Moving Average Ribbon (MMAR) | −2,3 (1 ч → 4 ч, −0,02%) | +1,8 (24 ч → 24 ч, +0,16%) | +32,7 / +25,7 |
| pta mmar.MMAR_25 | pandas-ta-classic: Madrid Moving Average Ribbon (MMAR) | −2,7* (1 ч → 4 ч, −0,02%) | +2,1 (24 ч → 24 ч, +0,21%) | +30,5 / +25,3 |
| pta mmar.MMAR_30 | pandas-ta-classic: Madrid Moving Average Ribbon (MMAR) | −2,6* (1 ч → 4 ч, −0,02%) | +2,2 (24 ч → 24 ч, +0,21%) | +28,0 / +24,9 |
| pta mmar.MMAR_35 | pandas-ta-classic: Madrid Moving Average Ribbon (MMAR) | −2,8* (1 ч → 4 ч, −0,02%) | +2,6 (24 ч → 24 ч, +0,29%) | +26,7 / +23,7 |
| finta EBBP.Bull. | finta: Bull power and bear power by Dr. Alexander Elder show where today’s high and low | −1,8 (4 ч → 4 ч, −0,01%) | +2,4 (24 ч → 24 ч, +0,24%) | +30,9 / +24,7 |
| finta EBBP.Bear. | finta: Bull power and bear power by Dr. Alexander Elder show where today’s high and low | −2,2* (1 ч → 4 ч, −0,02%) | −1,5 (1 ч → 4 ч, −0,05%) | +28,0 / +24,9 |
| свой VWAP 24: цена к средней цене сделок | своя | −2,6 (4 ч → 4 ч, −0,02%) | +2,5 (24 ч → 72 ч, +0,80%) | +29,9 / +24,8 |

### Семья «SWAK_GAUSS»: 28
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| SWAK_HP | TA-Lib: Swiss Army Knife - High-Pass Filter (timeperiod=20) | −2,7* (4 ч → 4 ч, −0,02%) | +1,3 (1 ч → 24 ч, +0,09%) | +38,5 / +26,2 |
| ALLIGATOR.lips | TA-Lib: Williams Alligator (jawperiod=13, jawshift=8, teethperiod=8, teethshift=5, lipsperiod=5, lipsshift=3) | −2,8* (4 ч → 4 ч, −0,02%) | +1,7 (24 ч → 168 ч, +1,10%) | +37,8 / +26,8 |
| ALMA | TA-Lib: Arnaud Legoux Moving Average (timeperiod=9, sigma=6.0, offset=0.85) | −2,0 (1 ч → 4 ч, −0,01%) | +1,5 (1 ч → 72 ч, +0,21%) | +33,6 / +22,8 |
| ICHIMOKU.tenkansen | TA-Lib: Ichimoku Kinko Hyo (tenkanperiod=9, kijunperiod=26, senkoubperiod=52) | −1,4 (4 ч → 24 ч, −0,03%) | +1,8 (4 ч → 24 ч, +0,13%) | +34,5 / +28,5 |
| SSF | TA-Lib: Ehlers SuperSmoother Filter (timeperiod=10) | −1,9 (4 ч → 4 ч, −0,02%) | +1,4 (1 ч → 4 ч, +0,05%) | +33,6 / +21,3 |
| SWAK_BUTTER | TA-Lib: Swiss Army Knife - Butterworth Filter (timeperiod=20) | −2,4 (4 ч → 4 ч, −0,02%) | +1,6 (24 ч → 72 ч, +0,45%) | +37,1 / +25,6 |
| SWAK_GAUSS | TA-Lib: Swiss Army Knife - Gaussian Filter (timeperiod=20) | −2,4 (4 ч → 4 ч, −0,02%) | +1,3 (4 ч → 72 ч, +0,40%) | +38,4 / +25,8 |
| T3 | TA-Lib: Triple Exponential Moving Average (T3) (timeperiod=5, vfactor=0.7) | −1,5 (1 ч → 4 ч, −0,01%) | +1,2 (1 ч → 72 ч, +0,15%) | +32,1 / +21,3 |
| HA.haopen | TA-Lib: Heikin-Ashi Candles | −2,1 (1 ч → 4 ч, −0,02%) | +1,5 (1 ч → 72 ч, +0,22%) | +33,2 / +23,6 |
| pta fwma | pandas-ta-classic: Fibonacci's Weighted Moving Average (FWMA) | −2,2 (4 ч → 4 ч, −0,02%) | +1,4 (1 ч → 72 ч, +0,22%) | +37,4 / +24,0 |
| pta jma | pandas-ta-classic: Jurik Moving Average Average (JMA) | −2,2 (4 ч → 4 ч, −0,02%) | −1,5 (4 ч → 4 ч, −0,04%) | +24,7 / +15,5 |
| pta pwma | pandas-ta-classic: Pascal's Weighted Moving Average (PWMA) | −2,5 (4 ч → 4 ч, −0,02%) | +1,3 (24 ч → 168 ч, +0,73%) | +35,8 / +24,6 |
| pta rainbow.RAINBOW_4 | pandas-ta-classic: Rainbow Charts | −2,2 (1 ч → 4 ч, −0,02%) | +1,9 (1 ч → 72 ч, +0,28%) | +34,4 / +21,3 |
| pta rainbow.RAINBOW_5 | pandas-ta-classic: Rainbow Charts | −2,3 (1 ч → 4 ч, −0,02%) | +1,8* (1 ч → 4 ч, +0,06%) | +33,6 / +22,2 |
| pta rainbow.RAINBOW_6 | pandas-ta-classic: Rainbow Charts | −2,0 (4 ч → 4 ч, −0,02%) | +1,2 (4 ч → 24 ч, +0,09%) | +35,8 / +23,0 |
| pta rainbow.RAINBOW_7 | pandas-ta-classic: Rainbow Charts | −2,1 (4 ч → 4 ч, −0,02%) | +1,0 (4 ч → 24 ч, +0,07%) | +35,4 / +24,1 |
| pta rainbow.RAINBOW_8 | pandas-ta-classic: Rainbow Charts | −2,2 (4 ч → 4 ч, −0,02%) | +1,1 (24 ч → 168 ч, +0,74%) | +35,4 / +24,3 |
| pta rainbow.RAINBOW_9 | pandas-ta-classic: Rainbow Charts | −2,5 (4 ч → 4 ч, −0,02%) | +1,3 (24 ч → 168 ч, +0,73%) | +35,8 / +24,6 |
| pta rainbow.RAINBOW_10 | pandas-ta-classic: Rainbow Charts | −2,2 (4 ч → 4 ч, −0,02%) | +1,3 (24 ч → 168 ч, +0,75%) | +35,1 / +25,0 |
| pta sinwma | pandas-ta-classic: Sine Weighted Moving Average (SWMA) | −2,8* (4 ч → 4 ч, −0,02%) | +1,8 (24 ч → 72 ч, +0,50%) | +35,4 / +26,1 |
| pta swma | pandas-ta-classic: Symmetric Weighted Moving Average (SWMA) | −2,5* (4 ч → 4 ч, −0,02%) | +1,6 (24 ч → 168 ч, +0,93%) | +36,3 / +25,4 |
| pta aberration.ABER_ZG_5_15 | pandas-ta-classic: Aberration | −1,8 (1 ч → 4 ч, −0,01%) | +1,4 (1 ч → 72 ч, +0,20%) | +33,5 / +23,5 |
| pta ichimoku.ITS_9 | pandas-ta-classic: Ichimoku Kinkō Hyō (ichimoku) | −1,4 (4 ч → 24 ч, −0,03%) | +1,8 (4 ч → 24 ч, +0,13%) | +34,5 / +28,5 |
| pta mmar.MMAR_10 | pandas-ta-classic: Madrid Moving Average Ribbon (MMAR) | −2,8* (4 ч → 4 ч, −0,02%) | +1,5 (24 ч → 24 ч, +0,10%) | +37,4 / +26,8 |
| finta MOBO.BB_UPPER | finta: "MOBO bands are based on a zone of 0.80 standard deviation with a 10 period look | −2,4* (4 ч → 4 ч, −0,02%) | +1,2 (1 ч → 72 ч, +0,18%) | +34,6 / +22,6 |
| finta MOBO.BB_MIDDLE | finta: "MOBO bands are based on a zone of 0.80 standard deviation with a 10 period look | −2,3 (4 ч → 4 ч, −0,02%) | +1,8 (24 ч → 168 ч, +1,00%) | +36,5 / +25,5 |
| finta MOBO.BB_LOWER | finta: "MOBO bands are based on a zone of 0.80 standard deviation with a 10 period look | −2,4* (4 ч → 4 ч, −0,02%) | +1,8 (24 ч → 168 ч, +0,94%) | +35,0 / +25,1 |
| finta VAMA | finta: Volume Adjusted Moving Average | −2,5 (4 ч → 4 ч, −0,02%) | +1,9 (1 ч → 72 ч, +0,29%) | +35,5 / +26,4 |

### Семья «MACD.macdsignal»: 15
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| AO | TA-Lib: Awesome Oscillator (fastperiod=5, slowperiod=34) | −1,6 (1 ч → 4 ч, −0,01%) | +2,0 (24 ч → 72 ч, +0,53%) | +13,1 / +19,5 |
| APO | TA-Lib: Absolute Price Oscillator (fastperiod=12, slowperiod=26, matype=1) | −2,2 (1 ч → 4 ч, −0,01%) | +1,8 (24 ч → 72 ч, +0,49%) | +13,1 / +18,5 |
| KST.kst | TA-Lib: Know Sure Thing (Pring) (roc1period=10, roc2period=15, roc3period=20, roc4period=30, sma1period=10, sma2period | −2,0 (1 ч → 4 ч, −0,01%) | +2,0 (24 ч → 24 ч, +0,19%) | +5,7 / +14,9 |
| KST.kstsignal | TA-Lib: Know Sure Thing (Pring) (roc1period=10, roc2period=15, roc3period=20, roc4period=30, sma1period=10, sma2period | −2,7 (24 ч → 24 ч, −0,12%) | +1,8* (1 ч → 24 ч, +0,19%) | +2,0 / +7,5 |
| KSTEXT.kst | TA-Lib: Know Sure Thing with controllable MA type (roc1period=10, roc2period=15, roc3period=20, roc4period=30, ma1peri | −2,0 (1 ч → 4 ч, −0,01%) | +2,0 (24 ч → 24 ч, +0,19%) | +5,7 / +14,9 |
| KSTEXT.kstsignal | TA-Lib: Know Sure Thing with controllable MA type (roc1period=10, roc2period=15, roc3period=20, roc4period=30, ma1peri | −2,7 (24 ч → 24 ч, −0,12%) | +1,8* (1 ч → 24 ч, +0,19%) | +2,0 / +7,5 |
| MACD.macd | TA-Lib: Moving Average Convergence/Divergence (fastperiod=12, slowperiod=26, signalperiod=9) | −2,2 (1 ч → 4 ч, −0,01%) | +1,8 (24 ч → 72 ч, +0,50%) | +13,1 / +18,5 |
| MACD.macdsignal | TA-Lib: Moving Average Convergence/Divergence (fastperiod=12, slowperiod=26, signalperiod=9) | −2,5 (1 ч → 4 ч, −0,01%) | +1,7 (4 ч → 4 ч, +0,04%) | +5,0 / +13,2 |
| MACDFIX.macd | TA-Lib: Moving Average Convergence/Divergence Fix 12/26 (signalperiod=9) | −2,1 (1 ч → 4 ч, −0,01%) | +1,7 (24 ч → 72 ч, +0,48%) | +12,9 / +18,5 |
| MACDFIX.macdsignal | TA-Lib: Moving Average Convergence/Divergence Fix 12/26 (signalperiod=9) | −2,5 (1 ч → 4 ч, −0,01%) | +1,6 (4 ч → 4 ч, +0,03%) | +5,0 / +13,1 |
| MACDV.macdvsignal | TA-Lib: MACD-V, Volatility Normalised Momentum (fastperiod=12, slowperiod=26, signalperiod=9) | −1,6 (1 ч → 4 ч, −0,01%) | +2,7 (24 ч → 24 ч, +0,25%) | +7,4 / +12,3 |
| PPO | TA-Lib: Percentage Price Oscillator (fastperiod=12, slowperiod=26, matype=1) | −2,1 (1 ч → 4 ч, −0,01%) | +1,7 (24 ч → 72 ч, +0,48%) | +12,9 / +18,2 |
| pta trixh.TRIX_18_9 | pandas-ta-classic: TRIX Histogram (TRIXH) | −2,1 (1 ч → 4 ч, −0,01%) | +2,0 (4 ч → 4 ч, +0,06%) | +2,8 / +9,7 |
| pta trixh.TRIXs_18_9 | pandas-ta-classic: TRIX Histogram (TRIXH) | −2,1 (24 ч → 24 ч, −0,10%) | +1,9* (1 ч → 24 ч, +0,22%) | −0,2 / +5,0 |
| pta ichimoku.ISA_9 | pandas-ta-classic: Ichimoku Kinkō Hyō (ichimoku) | −2,2 (1 ч → 4 ч, −0,02%) | +1,8* (1 ч → 24 ч, +0,19%) | +16,0 / +18,6 |

### Семья «pta rvgi.RVGI_14_4»: 11
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| CMOU | TA-Lib: Chande Momentum Oscillator (Unsmoothed) (timeperiod=14) | +2,3 (24 ч → 24 ч, +0,10%) | +1,9 (4 ч → 24 ч, +0,21%) | +24,3 / +26,0 |
| COPPOCK | TA-Lib: Coppock Curve (wmaperiod=10, roc1period=11, roc2period=14) | −1,4 (1 ч → 4 ч, −0,01%) | +2,1 (24 ч → 72 ч, +0,61%) | +14,1 / +21,1 |
| CTI | TA-Lib: Correlation Trend Indicator (timeperiod=20) | +1,4 (24 ч → 72 ч, +0,15%) | +2,1 (24 ч → 72 ч, +0,57%) | +15,2 / +18,1 |
| IMI | TA-Lib: Intraday Momentum Index (timeperiod=14) | +2,3 (24 ч → 24 ч, +0,10%) | +1,8 (4 ч → 72 ч, +0,53%) | +24,1 / +26,2 |
| SQZMOM.momentum | TA-Lib: Squeeze Momentum and Level (bbperiod=20, nbdev=2.0, kcperiod=20, factorwide=2.0, factornormal=1.5, factornarro | −1,0 (1 ч → 72 ч, −0,03%) | +1,8 (24 ч → 24 ч, +0,19%) | +14,8 / +23,1 |
| VORTEX.plusvi | TA-Lib: Vortex Indicator (timeperiod=14) | +2,1 (24 ч → 168 ч, +0,38%) | +1,9* (4 ч → 24 ч, +0,21%) | +22,7 / +24,8 |
| VORTEX.minusvi | TA-Lib: Vortex Indicator (timeperiod=14) | −2,9 (24 ч → 24 ч, −0,11%) | −1,8* (4 ч → 24 ч, −0,21%) | −22,3 / −23,9 |
| pta rsx | pandas-ta-classic: Relative Strength Xtra (rsx) | +1,9 (24 ч → 168 ч, +0,51%) | +1,7 (24 ч → 24 ч, +0,16%) | +19,6 / +21,9 |
| pta rvgi.RVGI_14_4 | pandas-ta-classic: Relative Vigor Index (RVGI) | +1,6 (24 ч → 168 ч, +0,31%) | +2,0* (4 ч → 24 ч, +0,24%) | +18,4 / +22,3 |
| pta rvgi.RVGIs_14_4 | pandas-ta-classic: Relative Vigor Index (RVGI) | +1,1 (24 ч → 168 ч, +0,23%) | +1,9 (4 ч → 24 ч, +0,21%) | +13,5 / +19,0 |
| pta squeeze_pro.SQZPRO_20_2.0_20_2_1.5_1 | pandas-ta-classic: Squeeze PRO(SQZPRO) | +1,6 (24 ч → 168 ч, +0,39%) | +2,5 (24 ч → 72 ч, +0,67%) | +14,5 / +20,4 |

### Семья «pta qqe.QQE_14_5_4.236_RSIMA»: 11
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| MACDV.macdv | TA-Lib: MACD-V, Volatility Normalised Momentum (fastperiod=12, slowperiod=26, signalperiod=9) | −1,6 (1 ч → 24 ч, −0,02%) | +2,4 (24 ч → 24 ч, +0,23%) | +15,7 / +17,0 |
| TSI | TA-Lib: True Strength Index (firstperiod=25, secondperiod=13) | −1,2 (1 ч → 24 ч, −0,01%) | +2,0 (4 ч → 24 ч, +0,21%) | +15,3 / +16,6 |
| WAVETREND.wt1 | TA-Lib: WaveTrend Oscillator (channelperiod=10, averageperiod=21, signalperiod=4) | −1,6 (1 ч → 72 ч, −0,10%) | +2,4 (24 ч → 24 ч, +0,21%) | +17,2 / +18,0 |
| WAVETREND.wt2 | TA-Lib: WaveTrend Oscillator (channelperiod=10, averageperiod=21, signalperiod=4) | −1,4 (1 ч → 72 ч, −0,09%) | +1,6 (24 ч → 72 ч, +0,39%) | +11,5 / +14,1 |
| SHARPE | TA-Lib: Rolling Sharpe Ratio (timeperiod=20, riskfreerate=0.0, annualization=252.0) | −1,1 (1 ч → 4 ч, −0,01%) | +2,8 (24 ч → 24 ч, +0,21%) | +22,6 / +22,4 |
| SORTINO | TA-Lib: Rolling Sortino Ratio (timeperiod=20, mar=0.0, annualization=252.0) | −1,1 (4 ч → 4 ч, −0,00%) | +2,2 (24 ч → 24 ч, +0,15%) | +23,4 / +23,0 |
| pta qqe.QQE_14_5_4.236_RSIMA | pandas-ta-classic: Quantitative Qualitative Estimation (QQE) | −1,2 (1 ч → 24 ч, −0,00%) | +2,4 (24 ч → 24 ч, +0,22%) | +21,7 / +20,2 |
| pta qqe.QQEb_l_14_5_4.236 | pandas-ta-classic: Quantitative Qualitative Estimation (QQE) | +1,5 (24 ч → 168 ч, +0,28%) | +2,5 (24 ч → 72 ч, +0,71%) | +18,6 / +17,7 |
| pta qqe.QQEb_s_14_5_4.236 | pandas-ta-classic: Quantitative Qualitative Estimation (QQE) | −1,1 (1 ч → 24 ч, −0,01%) | +2,5 (24 ч → 72 ч, +0,62%) | +17,4 / +19,0 |
| finta WTO.WT1. | finta: Wave Trend Oscillator source: http://www.fxcoaching.com/WaveTrend/ | −1,6 (1 ч → 72 ч, −0,10%) | +2,7 (24 ч → 24 ч, +0,25%) | +17,2 / +18,0 |
| finta WTO.WT2. | finta: Wave Trend Oscillator source: http://www.fxcoaching.com/WaveTrend/ | −1,4 (1 ч → 72 ч, −0,09%) | +1,8 (24 ч → 24 ч, +0,16%) | +11,5 / +14,1 |

### Семья «SI»: 9
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| BOP | TA-Lib: Balance Of Power | +2,6 (1 ч → 24 ч, +0,05%) | +2,1 (4 ч → 72 ч, +0,25%) | +24,8 / +18,3 |
| SI | TA-Lib: Wilder Swing Index (limitmove=3.0) | +2,8* (1 ч → 24 ч, +0,06%) | +1,6 (1 ч → 24 ч, +0,11%) | +31,6 / +17,1 |
| CPR.upperband | TA-Lib: Central Pivot Range | +2,3* (1 ч → 24 ч, +0,06%) | +1,7 (4 ч → 72 ч, +0,26%) | +26,2 / +17,2 |
| CPR.middleband | TA-Lib: Central Pivot Range | +2,4* (1 ч → 24 ч, +0,06%) | +1,8 (1 ч → 24 ч, +0,18%) | +26,6 / +17,7 |
| CPR.lowerband | TA-Lib: Central Pivot Range | +2,5* (1 ч → 24 ч, +0,06%) | +1,9 (1 ч → 24 ч, +0,17%) | +27,8 / +18,6 |
| pta slope | pandas-ta-classic: Slope | +2,7 (1 ч → 24 ч, +0,06%) | +1,6 (4 ч → 72 ч, +0,24%) | +30,4 / +14,6 |
| pta rainbow.RAINBOW_1 | pandas-ta-classic: Rainbow Charts | +2,7 (1 ч → 24 ч, +0,06%) | +1,6 (4 ч → 72 ч, +0,24%) | +30,4 / +14,6 |
| pta rainbow.RAINBOW_2 | pandas-ta-classic: Rainbow Charts | +2,5* (1 ч → 24 ч, +0,06%) | +1,7 (4 ч → 72 ч, +0,29%) | +28,6 / +17,4 |
| pta rainbow.RAINBOW_3 | pandas-ta-classic: Rainbow Charts | −2,3 (4 ч → 4 ч, −0,02%) | +1,8* (1 ч → 72 ч, +0,25%) | +31,0 / +19,6 |

### Семья «ROCR»: 9
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| CG | TA-Lib: Center of Gravity Oscillator (timeperiod=10) | −2,0 (4 ч → 4 ч, −0,01%) | +1,8 (24 ч → 72 ч, +0,52%) | +25,5 / +22,2 |
| MOM | TA-Lib: Momentum (timeperiod=10) | −2,6 (4 ч → 4 ч, −0,02%) | +2,1* (4 ч → 24 ч, +0,25%) | +30,4 / +25,1 |
| QSTICK | TA-Lib: Qstick (timeperiod=10) | −2,7 (4 ч → 4 ч, −0,02%) | +2,0* (4 ч → 24 ч, +0,25%) | +30,8 / +25,1 |
| ROC | TA-Lib: Rate of change : ((price/prevPrice)-1)*100 (timeperiod=10) | −2,6 (4 ч → 4 ч, −0,02%) | +2,1* (4 ч → 24 ч, +0,25%) | +30,4 / +25,1 |
| ROCP | TA-Lib: Rate of change Percentage: (price-prevPrice)/prevPrice (timeperiod=10) | −2,6 (4 ч → 4 ч, −0,02%) | +2,1* (4 ч → 24 ч, +0,25%) | +30,4 / +25,1 |
| ROCR | TA-Lib: Rate of change ratio: (price/prevPrice) (timeperiod=10) | −2,6 (4 ч → 4 ч, −0,02%) | +2,1* (4 ч → 24 ч, +0,25%) | +30,4 / +25,1 |
| ROCR100 | TA-Lib: Rate of change ratio 100 scale: (price/prevPrice)*100 (timeperiod=10) | −2,6 (4 ч → 4 ч, −0,02%) | +2,1* (4 ч → 24 ч, +0,25%) | +30,4 / +25,1 |
| LINEARREG_INTERCEPT | TA-Lib: Linear Regression Intercept (timeperiod=14) | −2,6 (4 ч → 4 ч, −0,02%) | +1,6 (4 ч → 24 ч, +0,18%) | +28,5 / +23,5 |
| LINEARREG_SLOPE | TA-Lib: Linear Regression Slope (timeperiod=14) | −1,7 (4 ч → 4 ч, −0,01%) | +1,9* (4 ч → 24 ч, +0,23%) | +20,1 / +20,6 |

### Семья «ATR»: 9
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| PLUS_DM | TA-Lib: Plus Directional Movement (timeperiod=14) | +0,8 (4 ч → 72 ч, +0,17%) | +1,7 (1 ч → 72 ч, +0,51%) | +14,9 / +13,0 |
| ADR | TA-Lib: Average Day Range (timeperiod=14) | +0,8 (4 ч → 72 ч, +0,14%) | +2,1 (4 ч → 4 ч, +0,08%) | +3,9 / +7,2 |
| ATR | TA-Lib: Average True Range (timeperiod=14) | +0,6 (1 ч → 72 ч, +0,11%) | +2,0 (4 ч → 4 ч, +0,08%) | +2,9 / +5,4 |
| NATR | TA-Lib: Normalized Average True Range (timeperiod=14) | +0,6 (1 ч → 72 ч, +0,11%) | +2,0 (4 ч → 4 ч, +0,08%) | +2,9 / +5,4 |
| ROGERSSATCHELL | TA-Lib: Rogers-Satchell Volatility (timeperiod=10, annualization=252.0) | +0,6 (4 ч → 72 ч, +0,12%) | +2,3 (4 ч → 4 ч, +0,08%) | +6,5 / +9,6 |
| pta aberration.ABER_ATR_5_15 | pandas-ta-classic: Aberration | +0,6 (1 ч → 72 ч, +0,12%) | +1,8 (4 ч → 4 ч, +0,07%) | +2,8 / +4,8 |
| pta hvol | pandas-ta-classic: Historical Volatility (HVOL) | +1,2 (4 ч → 72 ч, +0,20%) | +1,3 (4 ч → 4 ч, +0,04%) | +5,4 / +10,1 |
| pta thermo.THERMOma_20_2_0.5 | pandas-ta-classic: Elders Thermometer (THERMO) | +0,6 (1 ч → 72 ч, +0,10%) | +1,6 (1 ч → 4 ч, +0,07%) | +4,3 / +6,9 |
| finta VBM | finta: The Volatility-Based-Momentum (VBM) indicator, The calculation for a volatility  | +0,7 (24 ч → 168 ч, +0,20%) | +1,7 (24 ч → 24 ч, +0,15%) | +7,8 / +12,9 |

### Семья «MEDPRICE»: 6
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| IBS | TA-Lib: Internal Bar Strength | −1,4 (24 ч → 72 ч, −0,08%) | +1,5 (1 ч → 4 ч, +0,04%) | +16,8 / +13,0 |
| AVGPRICE | TA-Lib: Average Price | +2,3* (1 ч → 24 ч, +0,05%) | +1,9 (24 ч → 168 ч, +0,73%) | +27,0 / +15,8 |
| HA.haclose | TA-Lib: Heikin-Ashi Candles | +2,3* (1 ч → 24 ч, +0,05%) | +1,9 (24 ч → 168 ч, +0,73%) | +27,0 / +15,8 |
| MEDPRICE | TA-Lib: Median Price | −2,3* (4 ч → 4 ч, −0,02%) | +2,4* (24 ч → 168 ч, +0,91%) | +23,5 / +13,8 |
| TYPPRICE | TA-Lib: Typical Price | −2,3* (4 ч → 4 ч, −0,02%) | +2,4* (24 ч → 168 ч, +0,91%) | +23,5 / +13,8 |
| WCLPRICE | TA-Lib: Weighted Close Price | −2,3* (4 ч → 4 ч, −0,02%) | +2,4* (24 ч → 168 ч, +0,91%) | +23,5 / +13,8 |

### Семья «pta aobv.OBVe_4»: 6
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| OBV | TA-Lib: On Balance Volume | −2,1 (1 ч → 4 ч, −0,01%) | +2,1* (24 ч → 24 ч, +0,24%) | +18,7 / +18,6 |
| pta aobv.OBV | pandas-ta-classic: Archer On Balance Volume (AOBV) | −2,1 (1 ч → 4 ч, −0,01%) | +2,1* (24 ч → 24 ч, +0,24%) | +18,7 / +18,6 |
| pta aobv.OBV_min_2 | pandas-ta-classic: Archer On Balance Volume (AOBV) | −3,1 (1 ч → 4 ч, −0,02%) | +1,9* (24 ч → 24 ч, +0,24%) | +16,7 / +17,0 |
| pta aobv.OBV_max_2 | pandas-ta-classic: Archer On Balance Volume (AOBV) | −2,7 (1 ч → 4 ч, −0,02%) | +2,1* (24 ч → 24 ч, +0,26%) | +17,8 / +17,9 |
| pta aobv.OBVe_4 | pandas-ta-classic: Archer On Balance Volume (AOBV) | −2,0 (1 ч → 4 ч, −0,01%) | +2,1* (4 ч → 72 ч, +0,65%) | +14,8 / +18,7 |
| pta aobv.OBVe_12 | pandas-ta-classic: Archer On Balance Volume (AOBV) | −1,5 (1 ч → 4 ч, −0,01%) | +2,0* (4 ч → 72 ч, +0,62%) | +10,4 / +14,8 |

### Семья «KDJ.d»: 5
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| FISHER.fisher | TA-Lib: Fisher Transform (timeperiod=10) | +2,6 (24 ч → 72 ч, +0,28%) | +1,8 (4 ч → 24 ч, +0,14%) | +18,6 / +20,5 |
| FISHER.trigger | TA-Lib: Fisher Transform (timeperiod=10) | +2,8* (24 ч → 24 ч, +0,11%) | +2,1 (4 ч → 24 ч, +0,18%) | +13,7 / +16,8 |
| KDJ.k | TA-Lib: KDJ Stochastic (fastk_period=9, slowk_period=3, slowk_matype=13, slowd_period=3, slowd_matype=13) | +1,7 (24 ч → 24 ч, +0,07%) | +1,7 (1 ч → 72 ч, +0,29%) | +25,6 / +26,6 |
| KDJ.d | TA-Lib: KDJ Stochastic (fastk_period=9, slowk_period=3, slowk_matype=13, slowd_period=3, slowd_matype=13) | +2,0 (24 ч → 168 ч, +0,39%) | +1,8 (24 ч → 72 ч, +0,58%) | +19,2 / +21,9 |
| PSO | TA-Lib: Premier Stochastic Oscillator (fastk_period=8, emaperiod=5) | +2,1 (24 ч → 168 ч, +0,43%) | +2,3 (24 ч → 72 ч, +0,64%) | +18,7 / +22,6 |

### Семья «RMA»: 5
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| ICHIMOKU.senkouspanb | TA-Lib: Ichimoku Kinko Hyo (tenkanperiod=9, kijunperiod=26, senkoubperiod=52) | −2,4* (1 ч → 4 ч, −0,02%) | +2,1 (24 ч → 168 ч, +1,10%) | +17,9 / +21,7 |
| RMA | TA-Lib: Wilder's Smoothed Moving Average (timeperiod=30) | −2,5* (1 ч → 4 ч, −0,02%) | +2,4 (24 ч → 24 ч, +0,23%) | +21,0 / +20,6 |
| PERCENTILE | TA-Lib: Percentile (nearest rank) (timeperiod=100, percentile=50.0) | −2,0 (1 ч → 4 ч, −0,01%) | +2,7 (4 ч → 24 ч, +0,29%) | +13,9 / +14,9 |
| pta ichimoku.ISB_26 | pandas-ta-classic: Ichimoku Kinkō Hyō (ichimoku) | −1,8 (1 ч → 4 ч, −0,01%) | +2,6* (4 ч → 24 ч, +0,31%) | +13,1 / +14,5 |
| свой VWAP 72: цена к средней цене сделок | своя | −3,1 (1 ч → 4 ч, −0,02%) | +2,9* (4 ч → 4 ч, +0,06%) | +16,5 / +19,0 |

### Семья «pta zscore»: 5
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| pta zscore | pandas-ta-classic: Rolling Z Score | +2,0 (24 ч → 168 ч, +0,54%) | +2,9 (24 ч → 24 ч, +0,30%) | +29,8 / +27,8 |
| pta cdl_z.open_Z_30_1 | pandas-ta-classic: Candle Type: Z | +2,3 (24 ч → 24 ч, +0,11%) | +2,0 (24 ч → 72 ч, +0,44%) | +21,5 / +23,0 |
| pta cdl_z.high_Z_30_1 | pandas-ta-classic: Candle Type: Z | +2,1 (24 ч → 72 ч, +0,23%) | +2,3 (24 ч → 24 ч, +0,22%) | +26,0 / +25,6 |
| pta cdl_z.low_Z_30_1 | pandas-ta-classic: Candle Type: Z | +1,7 (24 ч → 24 ч, +0,08%) | +2,0 (24 ч → 24 ч, +0,17%) | +25,3 / +24,9 |
| pta cdl_z.close_Z_30_1 | pandas-ta-classic: Candle Type: Z | +2,0 (24 ч → 168 ч, +0,54%) | +2,9 (24 ч → 24 ч, +0,30%) | +29,8 / +27,8 |

### Семья «STOCH.slowk»: 4
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| KDJ.j | TA-Lib: KDJ Stochastic (fastk_period=9, slowk_period=3, slowk_matype=13, slowd_period=3, slowd_matype=13) | −1,7 (4 ч → 72 ч, −0,07%) | +1,9 (24 ч → 24 ч, +0,20%) | +27,5 / +27,0 |
| STOCH.slowk | TA-Lib: Stochastic (fastk_period=5, slowk_period=3, slowk_matype=0, slowd_period=3, slowd_matype=0) | −1,3 (4 ч → 72 ч, −0,05%) | +1,5 (1 ч → 72 ч, +0,23%) | +27,0 / +26,3 |
| STOCH.slowd | TA-Lib: Stochastic (fastk_period=5, slowk_period=3, slowk_matype=0, slowd_period=3, slowd_matype=0) | +1,8 (24 ч → 24 ч, +0,07%) | +1,5 (1 ч → 72 ч, +0,21%) | +21,7 / +24,4 |
| STOCHF.fastd | TA-Lib: Stochastic Fast (fastk_period=5, fastd_period=3, fastd_matype=0) | −1,3 (4 ч → 72 ч, −0,05%) | +1,5 (1 ч → 72 ч, +0,23%) | +27,0 / +26,3 |

### Семья «MACD.macdhist»: 4
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| MACD.macdhist | TA-Lib: Moving Average Convergence/Divergence (fastperiod=12, slowperiod=26, signalperiod=9) | +2,4 (24 ч → 24 ч, +0,13%) | −1,2 (1 ч → 4 ч, −0,12%) | +26,4 / +23,4 |
| MACDFIX.macdhist | TA-Lib: Moving Average Convergence/Divergence Fix 12/26 (signalperiod=9) | +2,3 (24 ч → 24 ч, +0,13%) | −1,2 (1 ч → 4 ч, −0,12%) | +26,5 / +23,3 |
| MACDV.macdvhist | TA-Lib: MACD-V, Volatility Normalised Momentum (fastperiod=12, slowperiod=26, signalperiod=9) | +2,7 (24 ч → 24 ч, +0,13%) | −2,5* (1 ч → 4 ч, −0,11%) | +26,0 / +23,5 |
| DEMA | TA-Lib: Double Exponential Moving Average (timeperiod=30) | −2,4* (4 ч → 4 ч, −0,02%) | +1,7 (24 ч → 24 ч, +0,20%) | +33,1 / +25,7 |

### Семья «MACDEXT.macd»: 4
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| MACDEXT.macd | TA-Lib: MACD with controllable MA type (fastperiod=12, fastmatype=0, slowperiod=26, slowmatype=0, signalperiod=9, sign | −1,3 (1 ч → 72 ч, −0,05%) | +1,6 (24 ч → 72 ч, +0,39%) | +8,2 / +18,0 |
| MACDEXT.macdsignal | TA-Lib: MACD with controllable MA type (fastperiod=12, fastmatype=0, slowperiod=26, slowmatype=0, signalperiod=9, sign | −1,6 (24 ч → 24 ч, −0,08%) | +1,5 (1 ч → 24 ч, +0,13%) | +2,8 / +11,0 |
| pta vwmacd.VWMACD_12_26_9 | pandas-ta-classic: Volume Weighted MACD (VWMACD) | −1,3 (1 ч → 24 ч, −0,02%) | +2,6 (24 ч → 72 ч, +0,69%) | +10,3 / +18,8 |
| pta vwmacd.VWMACDs_12_26_9 | pandas-ta-classic: Volume Weighted MACD (VWMACD) | +2,1 (4 ч → 72 ч, +0,23%) | +2,3 (24 ч → 24 ч, +0,22%) | +4,7 / +16,9 |

### Семья «KC.upperband»: 4
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| ACCBANDS.upperband | TA-Lib: Acceleration Bands (timeperiod=20) | −1,2 (4 ч → 4 ч, −0,01%) | −1,3 (1 ч → 4 ч, −0,04%) | +24,2 / +21,5 |
| KC.upperband | TA-Lib: Keltner Channels (timeperiod=20, atrperiod=10, nbdev=2.0) | −1,6* (1 ч → 4 ч, −0,01%) | +1,1 (4 ч → 24 ч, +0,11%) | +24,7 / +23,2 |
| pta aberration.ABER_SG_5_15 | pandas-ta-classic: Aberration | −1,1 (4 ч → 4 ч, −0,01%) | +0,8 (4 ч → 72 ч, +0,19%) | +27,9 / +18,0 |
| finta APZ.UPPER | finta: The adaptive price zone (APZ) is a technical indicator developed by Lee Leibfart | −1,0 (4 ч → 4 ч, −0,01%) | −1,8* (1 ч → 4 ч, −0,05%) | +22,8 / +17,2 |

### Семья «LINEARREG»: 4
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| HMA | TA-Lib: Hull Moving Average (timeperiod=20) | −1,6* (24 ч → 168 ч, −0,25%) | +0,6 (1 ч → 72 ч, +0,07%) | +25,1 / +17,9 |
| LINEARREG | TA-Lib: Linear Regression (timeperiod=14) | −1,7 (1 ч → 4 ч, −0,01%) | −1,1 (4 ч → 4 ч, −0,06%) | +22,4 / +14,6 |
| TSF | TA-Lib: Time Series Forecast (timeperiod=14) | −1,7 (24 ч → 168 ч, −0,30%) | +1,7 (24 ч → 24 ч, +0,22%) | +17,0 / +9,1 |
| pta po | pandas-ta-classic: Projection Oscillator (PO) | −1,7 (1 ч → 4 ч, −0,01%) | +1,1 (24 ч → 24 ч, +0,15%) | +22,4 / +14,6 |

### Семья «PERCENTB»: 3
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| CCI | TA-Lib: Commodity Channel Index (timeperiod=14) | +1,5 (24 ч → 24 ч, +0,07%) | +2,8 (24 ч → 24 ч, +0,32%) | +30,9 / +26,4 |
| PERCENTB | TA-Lib: Bollinger Bands %B (timeperiod=20, nbdevup=2.0, nbdevdn=2.0, matype=0) | −2,1 (4 ч → 4 ч, −0,01%) | +2,6 (24 ч → 24 ч, +0,25%) | +31,2 / +28,6 |
| pta pgo | pandas-ta-classic: Pretty Good Oscillator (PGO) | −2,1 (4 ч → 4 ч, −0,01%) | +2,0 (24 ч → 24 ч, +0,19%) | +34,3 / +28,1 |

### Семья «PSY»: 3
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| PSY | TA-Lib: Psychological Line (timeperiod=12) | −0,9 (1 ч → 72 ч, +0,03%) | +2,5 (24 ч → 72 ч, +0,54%) | +14,1 / +16,2 |
| pta psl | pandas-ta-classic: Psychological Line (PSL) | −1,0 (1 ч → 72 ч, +0,01%) | +2,5 (24 ч → 72 ч, +0,53%) | +14,5 / +16,2 |
| finta PZO | finta: The formula for PZO depends on only one condition: if today's closing price is h | −1,3 (24 ч → 168 ч, −0,16%) | +2,6 (24 ч → 72 ч, +0,81%) | +18,3 / +20,1 |

### Семья «MIDPRICE»: 3
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| WILLR | TA-Lib: Williams' %R (timeperiod=14) | −1,5 (4 ч → 24 ч, −0,02%) | +2,2 (24 ч → 24 ч, +0,23%) | +31,3 / +28,8 |
| MIDPOINT | TA-Lib: MidPoint over period (timeperiod=14) | −2,6* (4 ч → 4 ч, −0,02%) | +1,9* (4 ч → 24 ч, +0,19%) | +33,6 / +26,5 |
| MIDPRICE | TA-Lib: Midpoint Price over period (timeperiod=14) | −2,2* (4 ч → 4 ч, −0,02%) | +2,1 (24 ч → 24 ч, +0,16%) | +33,1 / +28,1 |

### Семья «DONCHIAN.upperband»: 3
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| BBANDS.upperband | TA-Lib: Bollinger Bands (timeperiod=20, nbdevup=2.0, nbdevdn=2.0, matype=0) | −2,5 (4 ч → 4 ч, −0,02%) | −1,3 (1 ч → 4 ч, −0,03%) | +21,4 / +14,9 |
| CKSP.highstop | TA-Lib: Chande Kroll Stop (timeperiod=10, multiplier=1.0, stopperiod=9) | −2,0 (4 ч → 4 ч, −0,01%) | +1,3 (24 ч → 72 ч, +0,47%) | +24,5 / +19,1 |
| DONCHIAN.upperband | TA-Lib: Donchian Channels (timeperiod=20) | −1,2 (1 ч → 72 ч, −0,13%) | −1,2 (1 ч → 4 ч, −0,03%) | +19,5 / +14,0 |

### Семья «pta stderr»: 3
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| AVGDEV | TA-Lib: Average Deviation (timeperiod=14) | +1,6 (4 ч → 24 ч, +0,06%) | +1,9 (24 ч → 24 ч, +0,18%) | +6,8 / +12,4 |
| pta entropy | pandas-ta-classic: Entropy (ENTP) | −1,2 (4 ч → 72 ч, −0,16%) | −1,8 (1 ч → 4 ч, −0,05%) | −7,2 / −11,4 |
| pta stderr | pandas-ta-classic: Standard Error (STDERR) | +1,5* (4 ч → 72 ч, +0,21%) | +1,4 (24 ч → 24 ч, +0,13%) | +6,4 / +12,0 |

### Семья «finta MSD»: 3
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| BBW | TA-Lib: Bollinger BandWidth (timeperiod=20, nbdevup=2.0, nbdevdn=2.0, matype=0) | +1,5 (4 ч → 24 ч, +0,06%) | +2,0* (4 ч → 4 ч, +0,07%) | +8,2 / +12,8 |
| pta mad | pandas-ta-classic: Rolling Mean Absolute Deviation | +1,3 (4 ч → 24 ч, +0,04%) | +2,4 (4 ч → 4 ч, +0,06%) | +6,1 / +11,4 |
| finta MSD | finta: Standard deviation is a statistical term that measures the amount of variability | +1,7 (4 ч → 4 ч, +0,01%) | +2,0* (4 ч → 4 ч, +0,07%) | +6,5 / +11,4 |

### Семья «pta hwma»: 3
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| pta hwma | pandas-ta-classic: HWMA (Holt-Winter Moving Average) | −2,3 (24 ч → 72 ч, −0,26%) | +2,2 (4 ч → 72 ч, +0,41%) | +15,9 / +6,9 |
| pta hwc.HWM | pandas-ta-classic: HWC (Holt-Winter Channel) | −2,3 (24 ч → 72 ч, −0,26%) | +2,2 (4 ч → 72 ч, +0,41%) | +15,9 / +6,9 |
| pta hwc.HWU | pandas-ta-classic: HWC (Holt-Winter Channel) | −2,5 (24 ч → 72 ч, −0,32%) | +1,5 (4 ч → 72 ч, +0,31%) | +16,3 / +6,8 |

### Семья «SWAK_2PHP»: 2
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| SWAK_2PHP | TA-Lib: Swiss Army Knife - Two-Pole High-Pass Filter (timeperiod=20) | +3,2* (1 ч → 24 ч, +0,05%) | +1,2 (1 ч → 4 ч, +0,07%) | +18,2 / +4,8 |
| FOSC | TA-Lib: Forecast Oscillator (timeperiod=5) | +2,9 (1 ч → 24 ч, +0,04%) | −1,0 (4 ч → 24 ч, −0,08%) | +13,6 / +2,5 |

### Семья «ADX»: 2
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| ADX | TA-Lib: Average Directional Movement Index (timeperiod=14) | +1,0 (1 ч → 24 ч, +0,02%) | +2,4* (1 ч → 72 ч, +0,50%) | +7,0 / +14,2 |
| ADXR | TA-Lib: Average Directional Movement Index Rating (timeperiod=14) | +1,2 (1 ч → 24 ч, +0,02%) | +2,6* (1 ч → 4 ч, +0,05%) | +5,4 / +9,7 |

### Семья «AROONOSC»: 2
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| AROON.aroonup | TA-Lib: Aroon (timeperiod=14) | −2,3 (4 ч → 24 ч, −0,06%) | +1,8 (1 ч → 72 ч, +0,24%) | +11,7 / +17,6 |
| AROONOSC | TA-Lib: Aroon Oscillator (timeperiod=14) | −3,0 (4 ч → 4 ч, −0,02%) | −2,7 (1 ч → 4 ч, −0,07%) | +13,5 / +18,8 |

### Семья «CHOP»: 2
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| CHOP | TA-Lib: Choppiness Index (timeperiod=14) | +2,7* (24 ч → 24 ч, +0,10%) | −2,0 (1 ч → 72 ч, −0,31%) | −7,0 / −10,8 |
| CHOPTR | TA-Lib: Choppiness Index (True Range Box) (timeperiod=14) | +2,7* (24 ч → 24 ч, +0,10%) | −2,0 (1 ч → 72 ч, −0,31%) | −7,0 / −10,8 |

### Семья «SMI.smi»: 2
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| SMI.smi | TA-Lib: Stochastic Momentum Index (timeperiod=13, fastperiod=2, slowperiod=25, signalperiod=9) | −1,1 (1 ч → 72 ч, −0,06%) | +2,1 (4 ч → 24 ч, +0,21%) | +12,0 / +17,4 |
| SMI.smisignal | TA-Lib: Stochastic Momentum Index (timeperiod=13, fastperiod=2, slowperiod=25, signalperiod=9) | −1,0 (1 ч → 24 ч, −0,01%) | +2,0 (4 ч → 4 ч, +0,03%) | +5,6 / +12,9 |

### Семья «SQZMOM.squeeze»: 2
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| SQZMOM.squeeze | TA-Lib: Squeeze Momentum and Level (bbperiod=20, nbdev=2.0, kcperiod=20, factorwide=2.0, factornormal=1.5, factornarro | +0,9 (1 ч → 4 ч, +0,01%) | −1,2 (1 ч → 72 ч, −0,19%) | −7,4 / −13,9 |
| pta squeeze_pro.SQZPRO_ON_WIDE | pandas-ta-classic: Squeeze PRO(SQZPRO) | −1,3 (4 ч → 24 ч, −0,04%) | −1,7 (4 ч → 24 ч, −0,13%) | −4,9 / −14,6 |

### Семья «WAD»: 2
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| WAD | TA-Lib: Williams' Accumulation/Distribution | +1,5 (1 ч → 4 ч, +0,01%) | +1,4 (4 ч → 72 ч, +0,52%) | +1,2 / +3,3 |
| pta wad | pandas-ta-classic: Williams Accumulation/Distribution (WAD) | +1,5 (1 ч → 4 ч, +0,01%) | +1,4 (4 ч → 72 ч, +0,52%) | +1,2 / +3,3 |

### Семья «ACCBANDS.lowerband»: 2
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| ACCBANDS.lowerband | TA-Lib: Acceleration Bands (timeperiod=20) | −1,6 (1 ч → 4 ч, −0,02%) | +1,9 (4 ч → 24 ч, +0,24%) | +24,6 / +22,3 |
| KC.lowerband | TA-Lib: Keltner Channels (timeperiod=20, atrperiod=10, nbdev=2.0) | −1,6 (1 ч → 4 ч, −0,01%) | +2,5 (24 ч → 24 ч, +0,26%) | +25,6 / +21,8 |

### Семья «CKSP.lowstop»: 2
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| CKSP.lowstop | TA-Lib: Chande Kroll Stop (timeperiod=10, multiplier=1.0, stopperiod=9) | −1,8 (4 ч → 4 ч, −0,01%) | +2,8 (24 ч → 24 ч, +0,26%) | +30,2 / +27,2 |
| DONCHIAN.lowerband | TA-Lib: Donchian Channels (timeperiod=20) | −1,2 (1 ч → 4 ч, −0,01%) | +2,5 (24 ч → 24 ч, +0,25%) | +27,6 / +25,3 |

### Семья «TEMA»: 2
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| TEMA | TA-Lib: Triple Exponential Moving Average (timeperiod=30) | −2,0 (4 ч → 4 ч, −0,02%) | −1,1 (1 ч → 24 ч, −0,07%) | +30,4 / +20,1 |
| ZLEMA | TA-Lib: Zero-Lag Exponential Moving Average (timeperiod=30) | −2,4 (4 ч → 4 ч, −0,02%) | +0,6 (4 ч → 72 ч, +0,21%) | +32,1 / +22,7 |

### Семья «TRANGE»: 2
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| TRANGE | TA-Lib: True Range | +0,9 (1 ч → 4 ч, +0,01%) | +2,3* (1 ч → 4 ч, +0,09%) | +7,5 / +11,7 |
| pta pdist | pandas-ta-classic: Price Distance (PDIST) | +0,7 (24 ч → 24 ч, +0,02%) | +1,9* (1 ч → 4 ч, +0,08%) | +8,1 / +12,5 |

### Семья «EMV»: 2
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| EMV | TA-Lib: Arms Ease of Movement (timeperiod=14, volumedivisor=10000.0) | +2,3 (24 ч → 72 ч, +0,28%) | −1,5 (1 ч → 4 ч, −0,05%) | +21,7 / +23,5 |
| pta eom | pandas-ta-classic: Ease of Movement (EOM) | +2,1 (24 ч → 72 ч, +0,25%) | −1,4 (1 ч → 4 ч, −0,05%) | +21,7 / +23,6 |

### Семья «KVO.kvosignal»: 2
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| KVO.kvo | TA-Lib: Klinger Volume Oscillator (fastperiod=34, slowperiod=55, signalperiod=13) | +2,4* (24 ч → 72 ч, +0,29%) | +2,2 (24 ч → 24 ч, +0,28%) | +17,5 / +20,9 |
| KVO.kvosignal | TA-Lib: Klinger Volume Oscillator (fastperiod=34, slowperiod=55, signalperiod=13) | +2,7 (24 ч → 72 ч, +0,25%) | +1,7 (24 ч → 24 ч, +0,23%) | +12,0 / +17,7 |

### Семья «MARKETFI»: 2
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| MARKETFI | TA-Lib: Market Facilitation Index | +1,0 (24 ч → 72 ч, +0,08%) | −1,1 (1 ч → 4 ч, −0,03%) | −1,2 / −3,9 |
| pta pvol | pandas-ta-classic: Price-Volume (PVOL) | −0,7 (24 ч → 168 ч, −0,00%) | +1,4 (1 ч → 4 ч, +0,05%) | +2,1 / +6,2 |

### Семья «pta brar.AR_26»: 2
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| pta brar.AR_26 | pandas-ta-classic: BRAR (BRAR) | +1,2 (4 ч → 72 ч, +0,13%) | +2,0 (24 ч → 24 ч, +0,19%) | +16,3 / +15,5 |
| pta brar.BR_26 | pandas-ta-classic: BRAR (BRAR) | −1,0 (1 ч → 72 ч, −0,01%) | +2,2 (24 ч → 24 ч, +0,21%) | +16,6 / +15,5 |

### Семья «pta aberration.ABER_XG_5_15»: 2
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| pta aberration.ABER_XG_5_15 | pandas-ta-classic: Aberration | −1,4 (1 ч → 4 ч, −0,01%) | +1,4 (1 ч → 24 ч, +0,16%) | +26,3 / +22,2 |
| finta APZ.LOWER | finta: The adaptive price zone (APZ) is a technical indicator developed by Lee Leibfart | +0,9 (1 ч → 72 ч, +0,14%) | +1,4 (4 ч → 24 ч, +0,19%) | +20,8 / +19,6 |

### Семья «finta CFI»: 2
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| finta CFI | finta: Cummulative Force Index. Adopted from  Elder's Force Index. | +2,2* (24 ч → 24 ч, +0,10%) | −1,7 (4 ч → 72 ч, −0,44%) | +0,2 / +1,8 |
| finta WOBV | finta: Weighted OBV Can also be seen as an OBV indicator that takes the price differenc | +2,3* (24 ч → 24 ч, +0,10%) | −2,0 (24 ч → 72 ч, −0,51%) | +0,8 / +2,9 |

## Одиночки: говорят своё
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| HT_DCPERIOD | TA-Lib: Hilbert Transform - Dominant Cycle Period | +1,9 (4 ч → 72 ч, +0,14%) | −0,9 (24 ч → 168 ч, −0,16%) | +3,3 / +7,5 |
| HT_DCPHASE | TA-Lib: Hilbert Transform - Dominant Cycle Phase | −0,9 (1 ч → 4 ч, −0,00%) | +1,9 (24 ч → 24 ч, +0,19%) | +0,0 / +0,3 |
| HT_PHASOR.inphase | TA-Lib: Hilbert Transform - Phasor Components | −1,5 (4 ч → 4 ч, −0,01%) | −2,4 (1 ч → 4 ч, −0,06%) | +9,0 / +12,4 |
| HT_PHASOR.quadrature | TA-Lib: Hilbert Transform - Phasor Components | +1,7* (24 ч → 24 ч, +0,07%) | −2,2 (1 ч → 4 ч, −0,07%) | +9,6 / +13,0 |
| HT_SINE.sine | TA-Lib: Hilbert Transform - SineWave | −2,4 (4 ч → 72 ч, −0,12%) | −2,7* (1 ч → 4 ч, −0,06%) | +13,0 / +10,9 |
| HT_SINE.leadsine | TA-Lib: Hilbert Transform - SineWave | +1,8 (1 ч → 72 ч, +0,08%) | −2,5 (1 ч → 24 ч, −0,10%) | +3,8 / +0,5 |
| HT_TRENDMODE | TA-Lib: Hilbert Transform - Trend vs Cycle Mode | −1,7 (4 ч → 72 ч, −0,12%) | +1,8* (4 ч → 24 ч, +0,15%) | +6,0 / +7,8 |
| SWAK_BP | TA-Lib: Swiss Army Knife - Band-Pass Filter (timeperiod=20, delta=0.1) | +1,3 (24 ч → 24 ч, +0,07%) | +1,9 (4 ч → 24 ч, +0,20%) | +17,4 / +16,9 |
| AC | TA-Lib: Accelerator/Decelerator Oscillator (fastperiod=5, slowperiod=34, signalperiod=5) | +2,4* (24 ч → 24 ч, +0,11%) | −1,7 (1 ч → 4 ч, −0,10%) | +24,1 / +19,2 |
| AROON.aroondown | TA-Lib: Aroon (timeperiod=14) | +2,0 (4 ч → 4 ч, +0,01%) | −2,6* (24 ч → 168 ч, −1,11%) | −8,4 / −14,9 |
| ASI | TA-Lib: Wilder Accumulative Swing Index (limitmove=3.0) | +1,3* (1 ч → 4 ч, +0,01%) | −0,8 (1 ч → 72 ч, −0,20%) | +4,4 / +7,5 |
| CRSI | TA-Lib: Connors Relative Strength Index (timeperiod=3, streakperiod=2, rankperiod=100) | +2,5 (1 ч → 24 ч, +0,06%) | +1,4 (4 ч → 72 ч, +0,25%) | +26,9 / +22,0 |
| DOSC | TA-Lib: Derivative Oscillator (timeperiod=14, firstperiod=5, secondperiod=3, signalperiod=9) | +2,4 (24 ч → 24 ч, +0,12%) | −3,0* (1 ч → 4 ч, −0,08%) | +26,2 / +21,8 |
| DPO | TA-Lib: Detrended Price Oscillator (timeperiod=20) | +2,1 (4 ч → 72 ч, +0,11%) | −1,9* (4 ч → 24 ч, −0,19%) | −13,1 / −13,2 |
| DX | TA-Lib: Directional Movement Index (timeperiod=14) | −2,2 (4 ч → 72 ч, −0,17%) | +2,4 (1 ч → 72 ч, +0,41%) | +4,5 / +13,7 |
| ER | TA-Lib: Kaufman Efficiency Ratio (timeperiod=10) | +2,2 (4 ч → 72 ч, +0,10%) | +2,3* (1 ч → 72 ч, +0,32%) | +5,6 / +12,5 |
| FRACTAL.swinghigh | TA-Lib: Williams Fractal (leftbars=2, rightbars=2) | +1,2 (24 ч → 168 ч, +0,21%) | −2,8* (4 ч → 72 ч, −0,42%) | +1,2 / +5,7 |
| FRACTAL.swinglow | TA-Lib: Williams Fractal (leftbars=2, rightbars=2) | +2,1 (4 ч → 24 ч, +0,04%) | +1,6 (1 ч → 4 ч, +0,05%) | +0,4 / +4,8 |
| GATOR.upper | TA-Lib: Gator Oscillator (jawperiod=13, jawshift=8, teethperiod=8, teethshift=5, lipsperiod=5, lipsshift=3) | +1,4* (1 ч → 72 ч, +0,10%) | +1,5* (1 ч → 72 ч, +0,39%) | +7,9 / +14,4 |
| GATOR.lower | TA-Lib: Gator Oscillator (jawperiod=13, jawshift=8, teethperiod=8, teethshift=5, lipsperiod=5, lipsshift=3) | +1,4* (24 ч → 72 ч, +0,17%) | −1,8* (1 ч → 4 ч, −0,04%) | −8,2 / −13,6 |
| MACDEXT.macdhist | TA-Lib: MACD with controllable MA type (fastperiod=12, fastmatype=0, slowperiod=26, slowmatype=0, signalperiod=9, sign | −2,3 (4 ч → 72 ч, −0,19%) | −1,5 (1 ч → 72 ч, −0,09%) | +13,9 / +15,3 |
| MFI | TA-Lib: Money Flow Index (timeperiod=14) | +2,1 (24 ч → 168 ч, +0,40%) | +1,9 (4 ч → 72 ч, +0,59%) | +17,6 / +21,2 |
| MINUS_DI | TA-Lib: Minus Directional Indicator (timeperiod=14) | +0,8 (4 ч → 4 ч, −0,00%) | −1,5 (24 ч → 72 ч, −0,30%) | −22,7 / −18,7 |
| MINUS_DM | TA-Lib: Minus Directional Movement (timeperiod=14) | +1,2 (1 ч → 4 ч, +0,01%) | +2,0 (1 ч → 4 ч, +0,07%) | −13,9 / −12,5 |
| PLUS_DI | TA-Lib: Plus Directional Indicator (timeperiod=14) | −1,8 (1 ч → 24 ч, −0,04%) | +1,3 (4 ч → 24 ч, +0,13%) | +22,1 / +20,1 |
| STC | TA-Lib: Schaff Trend Cycle (fastperiod=23, slowperiod=50, cycleperiod=10) | +2,2 (24 ч → 24 ч, +0,10%) | −2,4 (1 ч → 4 ч, −0,11%) | +14,0 / +18,5 |
| STOCHF.fastk | TA-Lib: Stochastic Fast (fastk_period=5, fastd_period=3, fastd_matype=0) | −1,7 (24 ч → 24 ч, −0,05%) | +1,4 (4 ч → 72 ч, +0,33%) | +27,3 / +26,2 |
| STOCHRSI.fastk | TA-Lib: Stochastic Relative Strength Index (timeperiod=14, fastk_period=5, fastd_period=3, fastd_matype=0) | +3,2* (1 ч → 24 ч, +0,06%) | −1,4 (4 ч → 4 ч, −0,02%) | +23,9 / +17,5 |
| STOCHRSI.fastd | TA-Lib: Stochastic Relative Strength Index (timeperiod=14, fastk_period=5, fastd_period=3, fastd_matype=0) | +2,0 (1 ч → 24 ч, +0,03%) | −1,6 (1 ч → 24 ч, −0,05%) | +22,4 / +20,3 |
| TRIX | TA-Lib: 1-day Rate-Of-Change (ROC) of a Triple Smooth EMA (timeperiod=30) | +1,5 (4 ч → 24 ч, +0,07%) | +2,5 (4 ч → 4 ч, +0,09%) | −0,2 / +3,2 |
| ULTOSC | TA-Lib: Ultimate Oscillator (timeperiod1=7, timeperiod2=14, timeperiod3=28) | +1,5 (24 ч → 24 ч, +0,07%) | −1,8 (1 ч → 4 ч, −0,05%) | +22,0 / +25,3 |
| VHF | TA-Lib: Vertical Horizontal Filter (timeperiod=28) | +1,3 (1 ч → 24 ч, +0,01%) | +2,1* (1 ч → 72 ч, +0,44%) | +7,6 / +14,9 |
| BBANDS.lowerband | TA-Lib: Bollinger Bands (timeperiod=20, nbdevup=2.0, nbdevdn=2.0, matype=0) | −1,2 (1 ч → 4 ч, −0,01%) | +2,3 (24 ч → 24 ч, +0,18%) | +27,6 / +24,4 |
| CE.long | TA-Lib: Chandelier Exit (timeperiod=22, multiplier=3.0) | −1,7 (4 ч → 24 ч, −0,05%) | +2,7 (1 ч → 4 ч, +0,07%) | +22,8 / +19,5 |
| CE.short | TA-Lib: Chandelier Exit (timeperiod=22, multiplier=3.0) | −2,0 (1 ч → 4 ч, −0,02%) | +1,5 (24 ч → 24 ч, +0,12%) | +23,9 / +28,4 |
| FRAMA | TA-Lib: Fractal Adaptive Moving Average (timeperiod=16) | −2,0 (4 ч → 4 ч, −0,02%) | +1,9 (1 ч → 72 ч, +0,35%) | +30,0 / +22,8 |
| KAMA | TA-Lib: Kaufman Adaptive Moving Average (timeperiod=30) | −2,8* (1 ч → 4 ч, −0,02%) | +1,6 (24 ч → 24 ч, +0,13%) | +23,3 / +22,3 |
| MAMA.mama | TA-Lib: MESA Adaptive Moving Average (fastlimit=0.5, slowlimit=0.05) | −2,2 (4 ч → 4 ч, −0,02%) | +2,1 (24 ч → 24 ч, +0,22%) | +33,1 / +24,7 |
| SAR | TA-Lib: Parabolic SAR (acceleration=0.02, maximum=0.2) | −1,8 (1 ч → 4 ч, −0,02%) | +1,8 (4 ч → 24 ч, +0,14%) | +26,5 / +23,7 |
| SAREXT | TA-Lib: Parabolic SAR - Extended (startvalue=0.0, offsetonreverse=0.0, accelerationinitlong=0.02, accelerationlong=0.0 | −2,1* (24 ч → 168 ч, −0,53%) | +1,8 (1 ч → 24 ч, +0,35%) | +15,1 / +16,3 |
| SUPERTREND.supertrend | TA-Lib: SuperTrend (timeperiod=10, multiplier=3.0) | −2,4* (1 ч → 4 ч, −0,02%) | +1,9 (24 ч → 24 ч, +0,22%) | +21,1 / +24,3 |
| SUPERTREND.trend | TA-Lib: SuperTrend (timeperiod=10, multiplier=3.0) | −2,6 (1 ч → 24 ч, −0,07%) | +1,6 (24 ч → 168 ч, +0,76%) | +9,9 / +11,5 |
| ZIGZAG.zigzag | TA-Lib: Zig Zag (sensitivity=5.0, mintrendlength=1) | −2,1 (24 ч → 72 ч, −0,12%) | +0,8 (24 ч → 72 ч, +0,10%) | +1,4 / −3,8 |
| ZIGZAG.trend | TA-Lib: Zig Zag (sensitivity=5.0, mintrendlength=1) | +0,9 (1 ч → 4 ч, +0,01%) | +1,4 (4 ч → 72 ч, +0,09%) | +16,2 / +22,8 |
| ZIGZAG.pivotidx | TA-Lib: Zig Zag (sensitivity=5.0, mintrendlength=1) | −2,5 (24 ч → 24 ч, −0,14%) | −1,9* (24 ч → 168 ч, −1,60%) | +6,6 / +1,1 |
| HA.hahigh | TA-Lib: Heikin-Ashi Candles | −1,4* (24 ч → 72 ч, −0,17%) | −1,4 (24 ч → 24 ч, −0,21%) | +10,0 / +1,8 |
| HA.halow | TA-Lib: Heikin-Ashi Candles | −0,9 (4 ч → 4 ч, −0,01%) | +1,8 (1 ч → 4 ч, +0,08%) | +19,7 / +19,8 |
| BETA | TA-Lib: Beta (timeperiod=5) | +2,4 (24 ч → 168 ч, +0,27%) | −2,3 (4 ч → 72 ч, −0,35%) | −4,9 / −5,3 |
| CORREL | TA-Lib: Pearson's Correlation Coefficient (r) (timeperiod=30) | +2,3 (4 ч → 24 ч, +0,06%) | +1,2 (4 ч → 24 ч, +0,10%) | +6,2 / +13,3 |
| KURTOSIS | TA-Lib: Rolling Excess Kurtosis (timeperiod=30) | −1,4 (1 ч → 72 ч, −0,05%) | −3,4* (24 ч → 168 ч, −1,89%) | −0,1 / −2,0 |
| LINEARREG_ANGLE | TA-Lib: Linear Regression Angle (timeperiod=14) | −2,3 (4 ч → 72 ч, −0,19%) | +2,9 (24 ч → 24 ч, +0,27%) | +17,5 / +17,9 |
| PERCENTRANK | TA-Lib: Percent Rank (timeperiod=100) | +2,6 (24 ч → 168 ч, +0,66%) | +2,6 (24 ч → 24 ч, +0,26%) | +22,4 / +19,9 |
| SKEW | TA-Lib: Rolling Skewness (timeperiod=30) | −2,8* (4 ч → 72 ч, −0,23%) | −3,8 (24 ч → 168 ч, −1,82%) | +4,2 / +7,3 |
| STDDEV | TA-Lib: Standard Deviation (timeperiod=5, nbdev=1.0) | +1,7 (24 ч → 168 ч, +0,39%) | +2,0 (24 ч → 24 ч, +0,25%) | +6,4 / +9,1 |
| VAR | TA-Lib: Variance (timeperiod=5, nbdev=1.0) | +1,3 (24 ч → 168 ч, +0,24%) | +2,2 (4 ч → 72 ч, +0,54%) | +6,2 / +11,1 |
| CVI | TA-Lib: Chaikin's Volatility (timeperiod=10, rocperiod=10) | +2,1 (24 ч → 72 ч, +0,19%) | +1,7 (4 ч → 72 ч, +0,49%) | +11,1 / +13,2 |
| MASSI | TA-Lib: Mass Index (fastperiod=9, slowperiod=25) | +2,4 (4 ч → 72 ч, +0,29%) | +2,2 (24 ч → 168 ч, +0,86%) | +7,8 / +14,5 |
| RVI | TA-Lib: Relative Volatility Index (timeperiod=14, stddevperiod=10) | +1,0 (4 ч → 4 ч, +0,01%) | +3,0 (24 ч → 72 ч, +0,82%) | +15,8 / +17,9 |
| RVIR | TA-Lib: Relative Volatility Index, refined high/low form (timeperiod=14, stddevperiod=10) | +1,4 (24 ч → 168 ч, +0,27%) | +2,5* (4 ч → 24 ч, +0,25%) | +18,3 / +19,6 |
| ULCER | TA-Lib: Ulcer Index (timeperiod=14) | +1,5 (4 ч → 4 ч, +0,01%) | +1,6 (1 ч → 4 ч, +0,07%) | −11,0 / −9,5 |
| ULCER_ROLL | TA-Lib: Ulcer Index, rolling high (timeperiod=14) | +1,2 (1 ч → 4 ч, +0,01%) | +1,2 (1 ч → 4 ч, +0,07%) | −8,1 / −7,6 |
| AD | TA-Lib: Chaikin A/D Line | +0,7 (24 ч → 168 ч, +0,20%) | +2,1* (4 ч → 24 ч, +0,24%) | +19,1 / +23,5 |
| ADOSC | TA-Lib: Chaikin A/D Oscillator (fastperiod=3, slowperiod=10) | +1,6 (24 ч → 24 ч, +0,11%) | −1,3* (1 ч → 4 ч, −0,06%) | +19,5 / +23,0 |
| CMF | TA-Lib: Chaikin Money Flow (timeperiod=20) | +1,5 (24 ч → 72 ч, +0,15%) | +1,8 (24 ч → 24 ч, +0,15%) | +15,7 / +19,8 |
| EFI | TA-Lib: Elder's Force Index (timeperiod=13) | −1,2 (1 ч → 4 ч, −0,01%) | +1,7* (24 ч → 24 ч, +0,17%) | +21,7 / +23,3 |
| NVI | TA-Lib: Negative Volume Index | +2,5* (24 ч → 168 ч, +0,69%) | +2,6* (1 ч → 72 ч, +0,84%) | +0,6 / +1,8 |
| PVI | TA-Lib: Positive Volume Index | −1,5 (24 ч → 72 ч, −0,19%) | −2,1 (1 ч → 72 ч, −0,69%) | +3,3 / +5,4 |
| PVO | TA-Lib: Percentage Volume Oscillator (fastperiod=12, slowperiod=26, matype=1) | −1,5 (1 ч → 24 ч, −0,04%) | −1,1 (1 ч → 24 ч, −0,18%) | +9,6 / +16,1 |
| PVT | TA-Lib: Price Volume Trend | −1,6 (1 ч → 24 ч, −0,03%) | +1,9* (24 ч → 24 ч, +0,22%) | +22,2 / +21,9 |
| RVOL | TA-Lib: Relative Volume (timeperiod=20) | +2,4 (24 ч → 72 ч, +0,32%) | −2,5 (24 ч → 168 ч, −1,38%) | +7,0 / +12,6 |
| VWAP | TA-Lib: Volume Weighted Average Price | −0,5 (1 ч → 72 ч, −0,08%) | +2,4* (1 ч → 24 ч, +0,27%) | +5,7 / +9,5 |
| pta cfo | pandas-ta-classic: Chande Forcast Oscillator (CFO) | +3,0 (1 ч → 24 ч, +0,04%) | +1,9 (1 ч → 4 ч, +0,09%) | +5,1 / −4,2 |
| pta inertia | pandas-ta-classic: Inertia (INERTIA) | +0,9 (24 ч → 168 ч, +0,18%) | +2,1 (24 ч → 24 ч, +0,20%) | +11,2 / +14,0 |
| pta lrsi | pandas-ta-classic: Laguerre RSI (LRSI) | +2,3 (24 ч → 24 ч, +0,09%) | +2,0 (24 ч → 72 ч, +0,54%) | +22,1 / +20,9 |
| pta qqe.QQE_14_5_4.236 | pandas-ta-classic: Quantitative Qualitative Estimation (QQE) | −1,3 (1 ч → 24 ч, −0,01%) | +2,2 (4 ч → 24 ч, +0,23%) | +10,6 / +13,7 |
| pta qqe.QQEl_14_5_4.236 | pandas-ta-classic: Quantitative Qualitative Estimation (QQE) | −2,1 (1 ч → 4 ч, −0,03%) | +1,6 (4 ч → 72 ч, +0,73%) | +14,5 / +16,5 |
| pta qqe.QQEs_14_5_4.236 | pandas-ta-classic: Quantitative Qualitative Estimation (QQE) | +2,5 (24 ч → 168 ч, +0,58%) | +4,1* (24 ч → 24 ч, +0,74%) | +3,9 / +3,8 |
| pta qqe.QQEd_14_5_4.236 | pandas-ta-classic: Quantitative Qualitative Estimation (QQE) | −1,8* (4 ч → 4 ч, −0,02%) | +1,2 (1 ч → 72 ч, +0,10%) | +12,3 / +20,5 |
| pta rvgi.RVGIh_14_4 | pandas-ta-classic: Relative Vigor Index (RVGI) | −2,0 (4 ч → 72 ч, −0,07%) | −2,8* (1 ч → 24 ч, −0,11%) | +23,0 / +17,1 |
| pta td_seq.TD_SEQ_UPa | pandas-ta-classic: TD Sequential (TD_SEQ) | +3,1 (24 ч → 72 ч, +0,41%) | −1,2 (24 ч → 24 ч, −0,20%) | +9,9 / +11,0 |
| pta td_seq.TD_SEQ_DNa | pandas-ta-classic: TD Sequential (TD_SEQ) | −1,7 (1 ч → 24 ч, −0,05%) | −1,9 (24 ч → 72 ч, −0,36%) | −5,6 / −2,5 |
| pta trixh.TRIXh_18_9 | pandas-ta-classic: TRIX Histogram (TRIXH) | +1,6 (24 ч → 24 ч, +0,10%) | −2,0 (1 ч → 4 ч, −0,06%) | +14,1 / +19,8 |
| pta vwmacd.VWMACDh_12_26_9 | pandas-ta-classic: Volume Weighted MACD (VWMACD) | −2,3 (4 ч → 72 ч, −0,17%) | +2,0 (24 ч → 72 ч, +0,52%) | +14,4 / +12,1 |
| pta squeeze_pro.SQZPRO_ON_NORMAL | pandas-ta-classic: Squeeze PRO(SQZPRO) | +2,1 (1 ч → 72 ч, +0,11%) | +1,4 (24 ч → 168 ч, +0,88%) | −4,9 / −7,8 |
| pta squeeze_pro.SQZPRO_ON_NARROW | pandas-ta-classic: Squeeze PRO(SQZPRO) | −1,5* (1 ч → 72 ч, −0,13%) | −1,3* (4 ч → 72 ч, −0,41%) | −1,1 / −1,5 |
| pta squeeze_pro.SQZPRO_OFF | pandas-ta-classic: Squeeze PRO(SQZPRO) | −2,4* (24 ч → 168 ч, −0,53%) | −2,5 (24 ч → 168 ч, −1,17%) | +6,1 / +10,7 |
| pta hilo.HILOl_13_21 | pandas-ta-classic: Gann HiLo Activator(HiLo) | −3,0 (4 ч → 4 ч, −0,05%) | +1,7* (1 ч → 4 ч, +0,15%) | +20,6 / +20,9 |
| pta hilo.HILOs_13_21 | pandas-ta-classic: Gann HiLo Activator(HiLo) | −2,8 (4 ч → 4 ч, −0,02%) | +2,9* (24 ч → 168 ч, +2,46%) | +15,7 / +10,8 |
| pta ttm_trend | pandas-ta-classic: TTM Trend (TTM_TRND) | −1,5 (4 ч → 72 ч, +0,01%) | −1,6 (4 ч → 4 ч, −0,03%) | +25,0 / +24,9 |
| pta decreasing | pandas-ta-classic: Decreasing | +1,6 (24 ч → 24 ч, +0,04%) | −2,2 (24 ч → 168 ч, −0,92%) | −9,1 / −12,9 |
| pta increasing | pandas-ta-classic: Increasing | −2,3 (24 ч → 24 ч, −0,10%) | −1,8* (1 ч → 72 ч, −0,25%) | +9,1 / +10,6 |
| pta decay | pandas-ta-classic: Decay | +2,4* (1 ч → 4 ч, +0,09%) | −1,6 (24 ч → 24 ч, −0,69%) | −1,0 / +1,2 |
| pta pmax | pandas-ta-classic: PMAX (Price Max) | −2,1 (1 ч → 4 ч, −0,02%) | +1,7* (4 ч → 24 ч, +0,23%) | +18,6 / +19,1 |
| pta amat.AMATe_LR_8_21_2 | pandas-ta-classic: Archer Moving Averages Trends (AMAT) | −2,3 (4 ч → 72 ч, −0,10%) | −3,0 (4 ч → 4 ч, −0,05%) | +19,0 / +23,8 |
| pta amat.AMATe_SR_8_21_2 | pandas-ta-classic: Archer Moving Averages Trends (AMAT) | −1,2 (1 ч → 24 ч, −0,03%) | −2,6* (24 ч → 72 ч, −0,72%) | −17,1 / −19,7 |
| pta hwc.HWL | pandas-ta-classic: HWC (Holt-Winter Channel) | −1,4 (24 ч → 168 ч, −0,30%) | −1,5 (24 ч → 72 ч, −0,30%) | +13,5 / +10,0 |
| pta thermo.THERMO_20_2_0.5 | pandas-ta-classic: Elders Thermometer (THERMO) | +1,4 (24 ч → 72 ч, +0,15%) | +2,0 (24 ч → 24 ч, +0,23%) | +5,2 / +9,7 |
| pta thermo.THERMOl_20_2_0.5 | pandas-ta-classic: Elders Thermometer (THERMO) | +2,0 (1 ч → 24 ч, +0,09%) | +1,6 (24 ч → 24 ч, +0,83%) | −0,4 / +2,3 |
| pta thermo.THERMOs_20_2_0.5 | pandas-ta-classic: Elders Thermometer (THERMO) | +1,8 (4 ч → 4 ч, +0,01%) | +2,7 (24 ч → 24 ч, +0,20%) | +6,0 / +8,6 |
| pta aobv.AOBV_LR_2 | pandas-ta-classic: Archer On Balance Volume (AOBV) | −1,6 (4 ч → 72 ч, −0,07%) | −2,7 (1 ч → 72 ч, −0,26%) | +14,6 / +17,8 |
| pta aobv.AOBV_SR_2 | pandas-ta-classic: Archer On Balance Volume (AOBV) | +2,0* (24 ч → 168 ч, +0,27%) | +1,8 (4 ч → 4 ч, +0,03%) | −13,5 / −17,0 |
| pta pvr | pandas-ta-classic: Price Volume Rank | −2,5 (1 ч → 4 ч, −0,01%) | −2,0* (4 ч → 72 ч, −0,17%) | −12,0 / −13,2 |
| pta vfi | pandas-ta-classic: Volume Flow Indicator (VFI) | +1,9* (1 ч → 24 ч, +0,08%) | +3,2* (24 ч → 168 ч, +2,70%) | +6,2 / +6,7 |
| pta vosc | pandas-ta-classic: Volume Oscillator (VOSC) | −1,4 (1 ч → 24 ч, −0,03%) | −1,7 (1 ч → 24 ч, −0,21%) | +7,2 / +12,8 |
| pta cdl_inside | pandas-ta-classic: Candle Type: Inside Bar | −2,3 (24 ч → 24 ч, −0,07%) | −2,2 (4 ч → 72 ч, −0,37%) | −1,9 / −1,4 |
| pta ebsw | pandas-ta-classic: Even Better SineWave (EBSW) | +2,1* (24 ч → 24 ч, +0,09%) | +2,6 (24 ч → 72 ч, +0,81%) | +14,7 / +15,8 |
| pta msw.MSW_SINE_5 | pandas-ta-classic: Mesa Sine Wave (MSW) | +1,6 (1 ч → 4 ч, +0,01%) | +1,4 (1 ч → 4 ч, +0,07%) | +2,7 / +0,2 |
| pta msw.MSW_LEAD_5 | pandas-ta-classic: Mesa Sine Wave (MSW) | −2,7 (24 ч → 72 ч, −0,21%) | −2,0 (1 ч → 72 ч, −0,15%) | −3,8 / −7,9 |
| pta smc_sweep | pandas-ta-classic: Smart Money Concept Liquidity Sweep (SMC_SWEEP) | +1,6 (24 ч → 72 ч, +0,14%) | +2,8* (1 ч → 4 ч, +0,05%) | +0,1 / −0,5 |
| finta BASP.Buy. | finta: BASP indicator serves to identify buying and selling pressure. | −1,3 (1 ч → 24 ч, −0,03%) | −1,4 (1 ч → 24 ч, −0,10%) | +15,8 / +16,0 |
| finta BASP.Sell. | finta: BASP indicator serves to identify buying and selling pressure. | +2,2 (24 ч → 24 ч, +0,05%) | −1,6 (24 ч → 168 ч, −0,96%) | +0,1 / +15,6 |
| finta FVE | finta: FVE is a money flow indicator, but it has two important innovations: first, the  | −1,0 (4 ч → 24 ч, −0,01%) | +1,9 (24 ч → 24 ч, +0,16%) | +16,9 / +20,8 |
| finta IFT_RSI | finta: Modified Inverse Fisher Transform applied on RSI. Suggested method to use any IF | −2,4* (24 ч → 72 ч, −0,27%) | +2,5 (1 ч → 72 ч, +0,39%) | +7,9 / +13,2 |
| finta VZO | finta: VZO uses price, previous price and moving averages to compute its oscillating va | −1,8 (1 ч → 72 ч, −0,00%) | +2,5* (24 ч → 24 ч, +0,31%) | +22,4 / +22,4 |
| свой VWAP 168: цена к средней цене сделок | своя | +2,1 (24 ч → 168 ч, +0,59%) | +4,0* (4 ч → 4 ч, +0,09%) | +10,9 / +12,8 |
| свой Хёрст: размах 64 к 16 | своя | −1,8 (4 ч → 24 ч, −0,07%) | −0,6 (24 ч → 168 ч, +0,09%) | +2,6 / +0,0 |
| свой Амихуд: ход на доллар | своя | −1,0 (4 ч → 24 ч, −0,04%) | −1,2 (4 ч → 4 ч, −0,03%) | −1,3 / −7,3 |
| свой Паркинсон к закрытиям | своя | −1,2 (4 ч → 4 ч, −0,01%) | +2,5 (1 ч → 24 ч, +0,19%) | −4,4 / −11,4 |
| свой хвост: верхние тени минус нижние 24 | своя | −1,6 (1 ч → 24 ч, −0,04%) | +1,4 (24 ч → 24 ч, +0,18%) | +3,8 / +4,7 |
| своя автокорреляция 1 за 72 | своя | −1,3 (1 ч → 72 ч, −0,08%) | −1,7 (24 ч → 168 ч, −1,01%) | +2,6 / +7,1 |
| своя асимметрия хода 72 | своя | −1,4 (1 ч → 24 ч, −0,04%) | +1,5 (4 ч → 4 ч, +0,06%) | +12,0 / +9,9 |
| свой оборот на росте минус на падении 48 | своя | −1,4 (24 ч → 24 ч, −0,04%) | +2,9* (24 ч → 24 ч, +0,39%) | +9,7 / +13,0 |
| своя круглая цена: до круглого числа | своя | +1,3 (4 ч → 24 ч, +0,05%) | +1,5 (4 ч → 72 ч, +0,29%) | +4,8 / +0,2 |
| свой спор: ход вверх без покупок 24 | своя | +1,2 (24 ч → 168 ч, +0,35%) | −0,9 (24 ч → 168 ч, −0,29%) | +19,0 / +19,9 |
| своё терпение: часов с прошлого максимума 168 | своя | −1,3 (24 ч → 168 ч, −0,16%) | −2,1 (1 ч → 72 ч, −0,54%) | −3,5 / −6,2 |
| своё сжатие: размах 12 к 168 | своя | +2,2* (24 ч → 72 ч, +0,28%) | +1,8 (4 ч → 4 ч, +0,05%) | +8,0 / +9,6 |
| своя доля трёх сильнейших ходов 72 | своя | +1,0* (1 ч → 24 ч, +0,03%) | −2,4* (1 ч → 4 ч, −0,06%) | −0,1 / +4,1 |

## Свечные модели
| Имя | Формула | Хор | Солисты | Толпа |
|---|---|---|---|---|
| CDL2CROWS | TA-Lib: Two Crows | +0,0 (1 ч → 4 ч, +nan%) | +0,0 (1 ч → 4 ч, +nan%) | +0,0 / +0,0 |
| CDL3BLACKCROWS | TA-Lib: Three Black Crows | +0,8 (1 ч → 72 ч, +0,39%) | −1,0 (1 ч → 24 ч, −1,90%) | +0,0 / +1,7 |
| CDL3INSIDE | TA-Lib: Three Inside Up/Down | −2,9* (24 ч → 168 ч, −1,03%) | +2,4 (24 ч → 168 ч, +1,77%) | +1,7 / +2,5 |
| CDL3LINESTRIKE | TA-Lib: Three-Line Strike | −1,6 (1 ч → 24 ч, −0,19%) | +1,8 (1 ч → 4 ч, +0,15%) | −2,2 / −5,6 |
| CDL3OUTSIDE | TA-Lib: Three Outside Up/Down | +0,9 (4 ч → 24 ч, +0,04%) | −2,9* (4 ч → 4 ч, −0,10%) | +7,5 / +9,1 |
| CDL3STARSINSOUTH | TA-Lib: Three Stars In The South | +0,0 (1 ч → 4 ч, +nan%) | +0,0 (1 ч → 4 ч, +nan%) | +0,0 / +0,0 |
| CDL3WHITESOLDIERS | TA-Lib: Three Advancing White Soldiers | −2,4 (1 ч → 4 ч, +0,02%) | −1,4 (4 ч → 24 ч, −1,23%) | −0,4 / +2,2 |
| CDLABANDONEDBABY | TA-Lib: Abandoned Baby (penetration=0.3) | +0,0 (1 ч → 4 ч, +nan%) | +0,0 (1 ч → 4 ч, +nan%) | +0,0 / +0,0 |
| CDLADVANCEBLOCK | TA-Lib: Advance Block | −2,3 (4 ч → 72 ч, −0,30%) | −1,4 (1 ч → 24 ч, −0,22%) | −6,4 / −8,3 |
| CDLBELTHOLD | TA-Lib: Belt-hold | −2,1 (24 ч → 24 ч, −0,10%) | −1,1 (1 ч → 72 ч, −0,10%) | +11,8 / +13,6 |
| CDLBREAKAWAY | TA-Lib: Breakaway | +0,0 (1 ч → 4 ч, +nan%) | +0,0 (1 ч → 4 ч, +nan%) | +0,0 / +0,0 |
| CDLCLOSINGMARUBOZU | TA-Lib: Closing Marubozu | +2,3 (1 ч → 24 ч, +0,06%) | +1,9 (4 ч → 72 ч, +0,30%) | +9,1 / +4,0 |
| CDLCONCEALBABYSWALL | TA-Lib: Concealing Baby Swallow | +0,0 (1 ч → 4 ч, +nan%) | +0,0 (1 ч → 4 ч, +nan%) | +0,0 / +0,0 |
| CDLCOUNTERATTACK | TA-Lib: Counterattack | +0,0 (1 ч → 4 ч, +nan%) | +0,0 (1 ч → 4 ч, +nan%) | +0,0 / +0,0 |
| CDLDARKCLOUDCOVER | TA-Lib: Dark Cloud Cover (penetration=0.5) | −2,2 (1 ч → 4 ч, −0,67%) | +0,8 (1 ч → 4 ч, +0,24%) | +0,0 / −1,3 |
| CDLDOJI | TA-Lib: Doji | −1,8 (1 ч → 4 ч, −0,01%) | +2,0 (1 ч → 24 ч, +0,05%) | +2,9 / +0,5 |
| CDLDOJISTAR | TA-Lib: Doji Star | −2,1 (24 ч → 24 ч, −0,26%) | −3,1 (1 ч → 72 ч, −0,73%) | −3,1 / −5,2 |
| CDLDRAGONFLYDOJI | TA-Lib: Dragonfly Doji | +1,1* (24 ч → 72 ч, +0,28%) | −4,0* (1 ч → 72 ч, −0,67%) | −0,7 / −0,7 |
| CDLENGULFING | TA-Lib: Engulfing Pattern | +1,6 (1 ч → 4 ч, +0,02%) | −1,4 (24 ч → 168 ч, −0,48%) | +6,5 / +10,5 |
| CDLEVENINGDOJISTAR | TA-Lib: Evening Doji Star (penetration=0.3) | −1,3 (1 ч → 24 ч, −0,19%) | +2,0 (24 ч → 24 ч, +1,37%) | +0,4 / −0,4 |
| CDLEVENINGSTAR | TA-Lib: Evening Star (penetration=0.3) | +2,7 (1 ч → 72 ч, +0,43%) | +3,1* (4 ч → 24 ч, +0,70%) | +0,1 / −3,0 |
| CDLGAPSIDESIDEWHITE | TA-Lib: Up/Down-gap side-by-side white lines | −2,7* (1 ч → 24 ч, −0,23%) | +1,6 (1 ч → 4 ч, +0,24%) | −1,4 / +0,5 |
| CDLGRAVESTONEDOJI | TA-Lib: Gravestone Doji | −2,1* (1 ч → 72 ч, −0,21%) | +1,3 (1 ч → 24 ч, +0,15%) | −0,6 / −4,3 |
| CDLHAMMER | TA-Lib: Hammer | −1,5 (1 ч → 4 ч, −0,02%) | −2,7 (24 ч → 24 ч, −0,29%) | −3,2 / −4,8 |
| CDLHANGINGMAN | TA-Lib: Hanging Man | +2,5* (4 ч → 72 ч, +0,23%) | +1,5 (1 ч → 72 ч, +0,27%) | +0,3 / +1,8 |
| CDLHARAMI | TA-Lib: Harami Pattern | +2,7* (24 ч → 24 ч, +0,21%) | −1,8 (24 ч → 24 ч, −0,22%) | −5,4 / −9,9 |
| CDLHARAMICROSS | TA-Lib: Harami Cross Pattern | +1,4 (24 ч → 72 ч, −0,12%) | +1,5 (1 ч → 4 ч, +0,05%) | −4,3 / −6,1 |
| CDLHIGHWAVE | TA-Lib: High-Wave Candle | +2,2* (4 ч → 72 ч, +0,09%) | +0,9 (24 ч → 168 ч, +0,37%) | −1,9 / +1,2 |
| CDLHIKKAKE | TA-Lib: Hikkake Pattern | −1,5 (24 ч → 168 ч, −0,19%) | −2,5* (24 ч → 168 ч, −0,84%) | +1,5 / +1,1 |
| CDLHIKKAKEMOD | TA-Lib: Modified Hikkake Pattern | +2,3 (24 ч → 72 ч, +0,88%) | −2,3* (4 ч → 72 ч, −0,94%) | −0,6 / +1,3 |
| CDLHOMINGPIGEON | TA-Lib: Homing Pigeon | +0,6 (1 ч → 24 ч, +0,13%) | +1,5 (4 ч → 24 ч, +3,32%) | +0,0 / −0,8 |
| CDLIDENTICAL3CROWS | TA-Lib: Identical Three Crows | −2,3 (1 ч → 24 ч, −0,44%) | +2,6 (24 ч → 168 ч, +4,18%) | +1,6 / −1,7 |
| CDLINNECK | TA-Lib: In-Neck Pattern | +0,0 (1 ч → 4 ч, +nan%) | +0,0 (1 ч → 4 ч, +nan%) | +0,0 / +0,0 |
| CDLINVERTEDHAMMER | TA-Lib: Inverted Hammer | −1,9* (24 ч → 72 ч, −0,80%) | −2,1 (1 ч → 4 ч, −0,35%) | −0,6 / −3,4 |
| CDLKICKING | TA-Lib: Kicking | +0,0 (1 ч → 4 ч, +nan%) | +0,0 (1 ч → 4 ч, +nan%) | +0,0 / +0,0 |
| CDLKICKINGBYLENGTH | TA-Lib: Kicking - bull/bear determined by the longer marubozu | +0,0 (1 ч → 4 ч, +nan%) | +0,0 (1 ч → 4 ч, +nan%) | +0,0 / +0,0 |
| CDLLADDERBOTTOM | TA-Lib: Ladder Bottom | +0,0 (1 ч → 4 ч, +nan%) | +0,0 (1 ч → 4 ч, +nan%) | +0,0 / +0,0 |
| CDLLONGLEGGEDDOJI | TA-Lib: Long Legged Doji | −1,9* (1 ч → 4 ч, −0,01%) | +1,7 (1 ч → 24 ч, +0,04%) | +2,8 / +0,7 |
| CDLLONGLINE | TA-Lib: Long Line Candle | −1,9 (24 ч → 72 ч, −0,16%) | +2,0 (1 ч → 4 ч, +0,06%) | +10,9 / +11,0 |
| CDLMARUBOZU | TA-Lib: Marubozu | −1,7 (4 ч → 4 ч, −0,03%) | +2,6 (1 ч → 4 ч, +0,10%) | +4,3 / +2,1 |
| CDLMATCHINGLOW | TA-Lib: Matching Low | −2,0 (24 ч → 72 ч, −0,27%) | −1,6 (24 ч → 72 ч, −0,54%) | −0,6 / −4,0 |
| CDLMATHOLD | TA-Lib: Mat Hold (penetration=0.5) | +0,0 (1 ч → 4 ч, +nan%) | +0,0 (1 ч → 4 ч, +nan%) | +0,0 / +0,0 |
| CDLMORNINGDOJISTAR | TA-Lib: Morning Doji Star (penetration=0.3) | −3,1 (24 ч → 24 ч, −0,77%) | +1,4 (1 ч → 4 ч, +0,19%) | −0,9 / +1,5 |
| CDLMORNINGSTAR | TA-Lib: Morning Star (penetration=0.3) | −1,6 (1 ч → 24 ч, −0,15%) | +1,5 (1 ч → 4 ч, +0,19%) | −0,5 / +3,7 |
| CDLONNECK | TA-Lib: On-Neck Pattern | +0,0 (1 ч → 4 ч, +nan%) | +0,0 (1 ч → 4 ч, +nan%) | +0,0 / +0,0 |
| CDLPIERCING | TA-Lib: Piercing Pattern | +0,0 (1 ч → 4 ч, +nan%) | +0,0 (1 ч → 4 ч, +nan%) | +0,0 / +0,0 |
| CDLRICKSHAWMAN | TA-Lib: Rickshaw Man | −2,4* (1 ч → 4 ч, −0,02%) | +1,5 (1 ч → 24 ч, +0,06%) | +2,8 / +0,6 |
| CDLRISEFALL3METHODS | TA-Lib: Rising/Falling Three Methods | +1,2 (1 ч → 4 ч, +0,11%) | +1,2 (1 ч → 24 ч, +0,68%) | +1,2 / +2,5 |
| CDLSEPARATINGLINES | TA-Lib: Separating Lines | −2,0* (24 ч → 24 ч, −0,26%) | −1,8 (4 ч → 72 ч, −0,72%) | +3,7 / +4,6 |
| CDLSHOOTINGSTAR | TA-Lib: Shooting Star | +1,5 (1 ч → 24 ч, +0,10%) | +2,0 (4 ч → 4 ч, +0,16%) | −1,3 / −1,8 |
| CDLSHORTLINE | TA-Lib: Short Line Candle | +1,8 (1 ч → 4 ч, +0,01%) | −1,7* (1 ч → 4 ч, −0,05%) | −2,2 / +3,0 |
| CDLSPINNINGTOP | TA-Lib: Spinning Top | −1,0 (24 ч → 24 ч, −0,06%) | −1,3 (4 ч → 4 ч, −0,04%) | −3,3 / +2,9 |
| CDLSTALLEDPATTERN | TA-Lib: Stalled Pattern | −1,7 (4 ч → 72 ч, −0,48%) | −1,7* (1 ч → 24 ч, −0,56%) | −5,0 / −4,7 |
| CDLSTICKSANDWICH | TA-Lib: Stick Sandwich | +1,8 (1 ч → 4 ч, +0,30%) | +1,5 (4 ч → 72 ч, +2,22%) | +0,0 / −0,1 |
| CDLTAKURI | TA-Lib: Takuri (Dragonfly Doji with very long lower shadow) | −1,0 (4 ч → 4 ч, −0,01%) | −3,4* (1 ч → 72 ч, −0,58%) | −0,6 / −0,8 |
| CDLTASUKIGAP | TA-Lib: Tasuki Gap | +1,2 (1 ч → 72 ч, +1,64%) | −1,9 (1 ч → 4 ч, −0,81%) | +0,0 / −0,1 |
| CDLTHRUSTING | TA-Lib: Thrusting Pattern | +2,2 (1 ч → 24 ч, +0,03%) | +2,3 (1 ч → 24 ч, +1,18%) | +0,0 / +0,0 |
| CDLTRISTAR | TA-Lib: Tristar Pattern | +2,0 (1 ч → 24 ч, +0,47%) | +3,1 (1 ч → 4 ч, +0,79%) | +3,5 / −1,0 |
| CDLUNIQUE3RIVER | TA-Lib: Unique 3 River | +0,0 (1 ч → 4 ч, +nan%) | −1,6 (1 ч → 4 ч, −1,42%) | +0,0 / +0,0 |
| CDLUPSIDEGAP2CROWS | TA-Lib: Upside Gap Two Crows | +0,0 (1 ч → 4 ч, +nan%) | +0,0 (1 ч → 4 ч, +nan%) | +0,0 / +0,0 |
| CDLXSIDEGAP3METHODS | TA-Lib: Upside/Downside Gap Three Methods | −1,9 (1 ч → 72 ч, −0,21%) | −2,1 (1 ч → 72 ч, −0,62%) | +0,9 / +0,8 |

## Знаменитые сигналы
47 видов, те же числа для входа против сигнала, который за 12 свечей не сработал. После 0,4% ни один не держит знак во все годы при t ≥ 3 ❌.
RSI 7, 14, 21 (выход из 30/70, вход в зону, пересечение 50) · MACD 12/26/9, 8/21/5, 5/35/5 (сигнал, ноль) · кресты средних 50/200, 20/50, 10/30 · цена через среднюю 20, 50, 200 · Боллинджер 2 и 2,5 (выход, возврат, сжатие и прорыв) · черепахи 20 и 55 · стохастик · ADX и DI · CCI 14, 20 · параболик · MFI · Арун · Вильямс · Ишимоку (облако, тенкан и киджун) · супертренд · OBV раньше цены · расхождение RSI · Демарк 9 · оборот ×5 · длинный хвост · NR7.

## Данные о людях
| Что | Хор | Солисты | Откуда |
|---|---|---|---|
| Позиции, сдвиг за сутки и неделю | ноль | ноль | архив Binance |
| Толпа: лонгов на один шорт | ноль | t −2,7 за сутки | архив Binance |
| Толпа × оборот дня к 20 дням | ноль | 🟡 неделя вниз, +1,2…+2,1% после издержек | архив Binance |
| Крупные счета | ноль | t 1,9–2,1 | архив Binance |
| Премия (базис) и фандинг | t −1,9 | t 4,8–5,0 до фандинга, после него ноль | архив Binance |
| Вошли за сутки | t 2,3 | t −2,2 | позиции и цена |
| Боль лонгов, боль шортов | ноль | шортов: t 4,1–4,9 до фандинга | позиции и цена |
| Покупки по рынку | ноль | ноль | архив Binance |
| Покупки по рынку × взлёт | 🟡 +3,1% | 🟡 +3,9% за сутки вниз | архив Binance |

## Не проверены и почему
| Что | Почему |
|---|---|
| pta squeeze_pro.SQZPRO_NO | всегда одно и то же |
| pta tos_stdevall.TOS_STDEVALL_LR, pta tos_stdevall.TOS_STDEVALL_L_1, pta tos_stdevall.TOS_STDEVALL_U_1, pta tos_stdevall.TOS_STDEVALL_L_2, pta tos_stdevall.TOS_STDEVALL_U_2, pta tos_stdevall.TOS_STDEVALL_L_3, pta tos_stdevall.TOS_STDEVALL_U_3, pta dpo, pta ichimoku.ICS_26 | подсматривает вперёд или переписывает прошлое, проверка усечением |
| pta long_run | требует двух заранее выбранных линий |
| pta short_run | требует двух заранее выбранных линий |
| finta EVSTC, finta EVWMA, finta EV_MACD | библиотека устарела и падает |
| finta SWI, finta TMF | не реализовано в самой библиотеке |
| MAVP (TA-Lib) | нужен ряд периодов, у него нет обычной настройки |
| Ликвидации | бесплатной истории нет; копятся вперёд в дневнике Hyperliquid |
| Стакан | есть архив Gate с 2024 года, на суточные сроки не считал; на минутах закрыт в `docs/NETS.md` |
| Авторские индикаторы TradingView | правила сайта запрещают роботу их читать |

## Очередь
- Ликвидации и порог терпения из дневника Hyperliquid: не раньше 30 дней записи.
- Профиль объёма по ценам и дельта по секундам: нужны сделки, а не свечи.
- Опционы: улыбка и гамма, копит `xfwd`.
- Толпа и покупки по рынку сразу на нескольких биржах.
