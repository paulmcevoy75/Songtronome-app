# Translating Songtronome

- `keys.txt` is the English, one text per line. **Never reorder or edit it once translations exist** (they refer to line numbers); add new texts at the end.
- `parts/<lang>.<chunk>.txt`: lines of `<line number>\t<translation>`; `merge.sh` joins them into `<lang>.txt`; `build.py` puts everything into the page.
- Leave a line out to keep the English. Leave out: Songtronome, Rubatronome, GrooveTronome; names of songs, rhythms, talas, ragas,
  instruments from a particular tradition (conga, darbuka, riq, surdo, mridangam, tabla, kanjira…), drum-kit pieces only where the
  English word is what musicians use, note names, people and companies in the credits.
- Keep every `{n}` (same count). Keep symbols (◆ ▶ ■ ½ → ♩ ♯ ♭) and abbreviations like BPM.
- Short labels stay short (buttons, tabs). Use the standard music words of each language (bar/measure, beat, accent, subdivision,
  time signature, tempo, metronome, tuner, drone, fermata).
- Machine-quality first pass by Claude (Nov 2026); have a native-speaking musician check each language before release.

## Glossary used so far (keep consistent)
Tab names — Simple / Tuner / Machine / International / Drone:
- es Simple / Afinador / Máquina / Internacional / Bordón · pt Simples / Afinador / Máquina / Internacional / Bordão
- fr Simple / Accordeur / Machine / International / Bourdon · de Einfach / Stimmgerät / Machine / International / Bordun
- it Semplice / Accordatore / Machine / Internazionale / Bordone · ru Простой / Тюнер / Machine / Ритмы мира / Бурдон
- tr Basit / Akort / Machine / Dünya / Dem · ar بسيط / المدوزن / Machine / العالمي / صوت ممتد
- hi सरल / ट्यूनर / Machine / अंतरराष्ट्रीय / ड्रोन · bn সরল / টিউনার / Machine / আন্তর্জাতিক / ড্রোন
- ta எளிய / ட்யூனர் / Machine / சர்வதேசம் / ஸ்ருதி · te సరళ / ట్యూనర్ / Machine / అంతర్జాతీయ / శ్రుతి
- kn ಸರಳ / ಟ್ಯೂನರ್ / Machine / ಅಂತರರಾಷ್ಟ್ರೀಯ / ಶ್ರುತಿ · ml ലളിതം / ട്യൂണർ / Machine / അന്താരാഷ്ട്രം / ശ്രുതി
- ja シンプル / チューナー / Machine / ワールド / ドローン · zh 简单 / 调音器 / Machine / 世界 / 持续音 · ko 심플 / 튜너 / Machine / 세계 / 드론
Songtronome, Rubatronome, GrooveTronome: never translated.
Beat / bar: es pulso/compás, pt tempo/compasso, fr temps/mesure, de Schlag/Takt, it movimento/battuta, ru доля/такт, tr vuruş/ölçü,
ar نبضة/مازورة, hi बीट/बार, bn বিট/বার, ta துடிப்பு/பார், te బీట్/బార్, kn ಬೀಟ್/ಬಾರ್, ml ബീറ്റ്/ബാർ, ja 拍/小節, zh 拍/小节, ko 박/마디.
Pattern: es patrón, pt padrão, fr motif, de Muster, it pattern, ru паттерн, tr kalıp, ar نمط, hi पैटर्न, bn প্যাটার্ন, ta முறை, te నమూనా, kn ಮಾದರಿ, ml മാതൃക, ja パターン, zh 节奏型, ko 패턴.
Trainer: es entrenador, pt treinador, fr entraîneur, de Trainer, it allenatore, ru тренажёр, tr çalıştırıcı, ar المدرّب, hi ट्रेनर, bn ট্রেনার, ta பயிற்சியாளர், te శిక్షకుడు, kn ತರಬೇತುದಾರ, ml പരിശീലകൻ, ja トレーナー, zh 训练器, ko 트레이너.
Block progress: block 1 = lines 1–340, block 2 = 341–680, block 3 = 681–1010, block 4 = 1011–1337.
