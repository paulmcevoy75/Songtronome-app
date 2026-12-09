# Sound sources

Every recording in the app comes from one of these free libraries. VCSL, VSCO 2 CE and the Karoryfer libraries (including Big Rusty Drums) are public domain (CC0); Naad is MIT licensed, which also allows use in a paid app as long as its copyright and licence notice is included (Settings → About shows it). Credit is given anyway, in the app (Settings → About) and here.

| Library | By | License | Where |
|---|---|---|---|
| Big Rusty Drums | Karoryfer Samples | CC0 1.0 | https://github.com/sfzinstruments/karoryfer.big-rusty-drums |
| Versilian Community Sample Library (VCSL) | Versilian Studios LLC | CC0 1.0 | https://github.com/sgossner/VCSL |
| Naad | Oormi Creations and contributors | MIT | https://github.com/oormicreations/naad |
| VSCO 2 Community Edition | Versilian Studios LLC | CC0 1.0 | https://github.com/sgossner/VSCO-2-CE |
| Sneaky Bass | Karoryfer Samples | CC0 1.0 | https://github.com/sfzinstruments/karoryfer.sneakybass |
| Black and Blue Basses | Karoryfer Samples | CC0 1.0 | https://github.com/sfzinstruments/karoryfer.black-and-blue-basses |
| Growly Bass | Karoryfer Samples | CC0 1.0 | https://github.com/sfzinstruments/karoryfer.growlybass |
| Cowsynth | Karoryfer Samples | CC0 1.0 | https://github.com/sfzinstruments/karoryfer.cowsynth |

All other sounds are synthesized in code (`WSYN` and the drum recipes in `web/Songtronome.html`), including the 808 and 909 drum-machine kits.

## How the files were made

1. `prepare.py VCSL_DIR SMDRUMS_DIR` → `wav/*.wav`: mono, 32 kHz, trimmed to the hit, faded out, peak 0.5.
2. `calibrate.py` → puts them in the HTML (between `/*SAMPLES-BEGIN*/` and `/*SAMPLES-END*/`) with a gain for each, so each recording is as loud as the synthesized sound it replaces.

## Every file

| App sound | Library | Source file |
|---|---|---|
| `kit_kick` | Big Rusty Drums | Samples/kick_24/kick (kick + overheads), about 70% velocity |
| `kit_snare` | Big Rusty Drums | Samples/snare_14/center (top, bottom + overheads), about 70% velocity |
| `kit_rim` | Big Rusty Drums | Samples/snare_14/sidestick rr1, about 70% velocity |
| `kit_hat` | Big Rusty Drums | Samples/hihat_14/tc (tight closed), about 70% velocity |
| `kit_openhat` | Big Rusty Drums | Samples/hihat_14/open, about 70% velocity |
| `kit_pedal` | Big Rusty Drums | Samples/hihat_14/chik (foot), about 70% velocity |
| `kit_ride` | Big Rusty Drums | Samples/ride_22/rd rr1, about 70% velocity |
| `kit_ride2` | Big Rusty Drums | Samples/ride_22/rd rr2, about 70% velocity |
| `kit_crash` | Big Rusty Drums | Samples/crash_17/cr, about 70% velocity |
| `tom_h` | Big Rusty Drums | Samples/tom_14/center, about 70% velocity |
| `tom_l` | Big Rusty Drums | Samples/tom_18/center, about 70% velocity |
| `tom_f` | Big Rusty Drums | Samples/tom_22/center, about 70% velocity |
| `rim` | Big Rusty Drums | Samples/snare_14/sidestick rr2, about 70% velocity |
| `clap` | VCSL | Idiophones/Struck Idiophones/Claps/SoloClap_vl3.wav |
| `palma` | VCSL | Idiophones/Struck Idiophones/Claps/Clap_rr2.wav |
| `palma2` | VCSL | Idiophones/Struck Idiophones/Claps/Clap_rr3.wav |
| `cajon_b` | VCSL | Idiophones/Struck Idiophones/Cajon/Cajon_hit3_f_rr1.wav |
| `cajon_s` | VCSL | Idiophones/Struck Idiophones/Cajon/Cajon_hit1_f_rr1.wav |
| `nudillo` | VCSL | Idiophones/Struck Idiophones/Cajon/Cajon_hit1_mp_rr1.wav |
| `clave` | VCSL | Idiophones/Struck Idiophones/Claves/Claves1_Hit_v2_rr1_Mid.wav |
| `kit_clave` | VCSL | Idiophones/Struck Idiophones/Claves/Claves1_Hit_v3_rr1_Mid.wav |
| `camp_l` | VCSL | Idiophones/Struck Idiophones/Cowbells/Cowbell1_Hit_v3_rr1_Mid.wav |
| `camp_h` | VCSL | Idiophones/Struck Idiophones/Cowbells/Cowbell2_Normal_v3_rr1_Mid.wav |
| `bbell_l` | VCSL | Idiophones/Struck Idiophones/Cowbells/Cowbell1_Muted_v3_rr1_Mid.wav |
| `bbell_h` | VCSL | Idiophones/Struck Idiophones/Cowbells/Cowbell2_Muted_v3_rr1_Mid.wav |
| `kit_cowbell` | VCSL | Idiophones/Struck Idiophones/Cowbells/Cowbell1_Hit_v3_rr1_Mid.wav |
| `ago_h` | VCSL | Idiophones/Struck Idiophones/Agogo Bells/Agogo_High_v2_rr1_Mid.wav |
| `ago_l` | VCSL | Idiophones/Struck Idiophones/Agogo Bells/Agogo_Low_v2_rr1_Mid.wav |
| `kit_bell` | VCSL | Idiophones/Struck Idiophones/Agogo Bells/Agogo_High_v3_rr1_Mid.wav |
| `conga_o` | VCSL | Membranophones/Struck Membranophones/Conga/Conga_HitN_v2_rr1_Sum.wav |
| `conga_s` | VCSL | Membranophones/Struck Membranophones/Conga/Quinto_HitN_v3_rr1_Sum.wav |
| `conga_h` | VCSL | Membranophones/Struck Membranophones/Conga/Conga_HitFM_v1_rr1_Sum.wav |
| `conga_b` | VCSL | Membranophones/Struck Membranophones/Conga/Tumba_HitN_v3_rr1_Sum.wav |
| `bongo_h` | VCSL | Membranophones/Struck Membranophones/Bongos/BongoH_Hit1_v2_rr1_Mid.wav |
| `bongo_l` | VCSL | Membranophones/Struck Membranophones/Bongos/BongoL_Hit1_v2_rr1_Mid.wav |
| `bongo_x` | VCSL | Membranophones/Struck Membranophones/Bongos/BongoH_HitMuted1_v2_rr1_Mid.wav |
| `guiro_s` | VCSL | Idiophones/Struck Idiophones/Guiro/Guiro_Hit_rr1_Mid.wav |
| `maraca` | VCSL | Idiophones/Struck Idiophones/Shaker, Small/Mid_Shaker_Slap_rr1.wav |
| `ganza` | VCSL | Idiophones/Struck Idiophones/Shaker, Small/Mid_ShakerHighFaster_Down_rr1.wav |
| `shek` | VCSL | Idiophones/Struck Idiophones/Cabasa/Cabasa1_Hit_rr1_Mid.wav |
| `shek_b` | VCSL | Idiophones/Struck Idiophones/Shaker, Large/LShaker_Hit_rr1_Mid.wav |
| `tri_o` | VCSL | Idiophones/Struck Idiophones/Triangles/Triangle1_Hit_v2_rr1_Mid.wav |
| `tri_x` | VCSL | Idiophones/Struck Idiophones/Triangles/Triangle1_HitM_v1_rr2_Mid.wav |
| `pand_j` | VCSL | Idiophones/Struck Idiophones/Tambourine 1/Tamb1_Shake_rr1_Mid.wav |
| `riq_X` (file `riq_X_loud.wav`) | VCSL | Idiophones/Struck Idiophones/Tambourine 1/Tamb1_Hit_v2_rr1_Mid.wav |
| `riq_x` | VCSL | Idiophones/Struck Idiophones/Tambourine 2/Tamb2_Hit_v1_rr1_Mid.wav |
| `darb_D` | VCSL | Membranophones/Struck Membranophones/Darbuka/Darbuka_1_hit_vl2_rr1.wav |
| `darb_T` | VCSL | Membranophones/Struck Membranophones/Darbuka/Darbuka_2_hit_vl2_rr1.wav |
| `darb_k` | VCSL | Membranophones/Struck Membranophones/Darbuka/Darbuka_3_hit_vl2_rr1.wav |
| `def_D` | VCSL | Membranophones/Struck Membranophones/Frame Drum/HDrumL_Hit_v2_rr1_Sum.wav |
| `def_T` | VCSL | Membranophones/Struck Membranophones/Frame Drum/HDrumS_HitMuted_v2_rr1_Sum.wav |
| `ting` | VCSL | Idiophones/Struck Idiophones/Finger Cymbals/Fing_Cymb.wav |
| `sp_wood` | VCSL | Idiophones/Struck Idiophones/Woodblock/wood_click_mp.wav |
| `na` | Naad | Bol/Na/Na07.wav |
| `tin` | Naad | Bol/Tin/Tin05.wav |
| `tun` | Naad | Bol/Tun/Tun06.wav |
| `ti` | Naad | Bol/Ti/Ti03.wav |
| `ge` | Naad | Bol/Ge/Ge03.wav |
| `ke` | Naad | Bol/Ke/Ke07.wav |
| `tanpura` | Naad | Bol/Acc/Tanpura_SaPa_G.wav (whole cycle, looped) |
| `bu_28` … `bu_53` | Sneaky Bass | Samples/finger/sneakybass_* (upright, one note per fourth) |
| `be_28` … `be_53` | Black and Blue Basses | Samples/darkblack/reg/darkblack_* (electric, fingered) |
| `bj_28` … `bj_51` | Growly Bass | sustain/* (electric, jazz) |
| `dc_36` … `dc_64` | VSCO 2 CE | Strings/Cello Section/susvib/susvib_* (looped) |
| `dv_48` … `dv_69` | VSCO 2 CE | Strings/Viola Section/susvib/ViolaEns_susvib_* (looped) |
| `do_36` … `do_60` | VCSL | Aerophones/Edge-blown Aerophones/Pipe Organ/Quiet/NT5_Man3Quiet_* (looped) |
| `dp_43`, `dp_45` | Cowsynth | natural g2 / a2 drones (looped) |
