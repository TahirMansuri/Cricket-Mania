# क्रिकेट मेनिया (Cricket Mania)

A 3D cricket game that runs in the browser on phones and computers, with nothing to install. Bat, bowl and listen to commentary in Marathi, Hindi or English.

गल्लीत, टर्फवर किंवा मोकळ्या मैदानात खेळा: आधी गोलंदाजी, मग फलंदाजी, दोन-दोन षटकं.

By **Tahir Husen Najir Mansuri**, Shahada, Nandurbar district, Maharashtra.

## Play

Serve the folder with any web server and open `index.html`, for example `python3 -m http.server`. An internet connection is needed, because Three.js and the fonts load from a CDN.

To give the game its own link with GitHub Pages: **Settings > Pages > Deploy from a branch > main > / (root)**.

## Features

- **Three themes:** the street (a school, houses, windows that break), a night turf with floodlights and nets, and a dry village ground in the morning sun with a chalk boundary, parked bikes and ploughed fields.
- **Three modes:** full match, batting only, bowling only.
- **Three levels:** Normal, Medium, High. Each level keeps its own match number.
- **15 batting shots.** The angle of the swipe is the angle of the shot.
- **Four deliveries:** fast, slow, off spin, leg spin.
- **Commentary by two voices** in three languages, with a crowd that reacts.

## Controls

| Action | Phone | Computer |
| --- | --- | --- |
| Bat | Swipe when the ball arrives | Swipe with the mouse, or arrow keys |
| Ground or lofted shot | Round button | Shift or L |
| Choose where to pitch | Drag the red mark | Drag, or arrow keys |
| Choose the delivery | Buttons | 1 to 4 |
| Bowl, then stop the needle in green | Red button | Space |

## Rules

| | Street | Turf | Ground |
| --- | --- | --- | --- |
| Six | Wall on the full | Net on the full | Over the rope on the full |
| Four | Wall after a bounce | Net after a bounce | Over the rope after a bounce |
| Out | Over the roof, caught, bowled, run out | Caught (also off the top net), bowled, run out | Caught, bowled, run out |

An innings is 2 overs or 3 wickets.

## Files

| File | What it holds |
| --- | --- |
| `index.html` | Page, styles, menus |
| `game.js` | Rules, shots, bowling, camera, sound, commentary |
| `people.js`, `men.js`, `*.webp` | Players: skeleton and poses, models, clothes |
| `world.js`, `turf.js`, `maidan.js` | The three themes |
| `voice-*.js`, `crowd.js` | Commentary and crowd sound |
| `music.js` | Menu music, an original tune made by `tools/voice/music.py` |
| `tools/` | Scripts that made the models and voices. The game does not need them. |

## Credits

- [Three.js](https://threejs.org), MIT
- Player models based on [MakeHuman](http://www.makehumancommunity.org) assets, CC0
- Marathi commentary voice made with [ElevenLabs](https://elevenlabs.io).
- Hindi and English commentary voices generated with [Kokoro](https://github.com/hexgrad/kokoro) (Apache 2.0) and [Supertonic 3](https://github.com/supertone-inc/supertonic) (model under OpenRAIL-M). The lines are original, and no real commentator is recorded or imitated.
- Fonts: Baloo 2 and Kalam, SIL Open Font License
