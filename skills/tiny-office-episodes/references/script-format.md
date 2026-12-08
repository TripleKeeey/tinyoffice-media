# Формат эпизода (JSON)

```json
{
 "episode": 1,
 "speed": 1.12,                       // общий темп речи
 "pace": 0.10,                        // пауза после реплики, с (по умолчанию 0.12)
 "hook": "I gave AI my business. It *fired* me.",   // *слово* = розовая подсветка
 "hook_until": 2.6,                   // сколько висит хук, потом шапка и счётчик
 "header": "TinyOfficeLab · Day 1 · made by AI agents",
 "counter": "Sales: *$0* / goal $100 a day",
 "progress": true,                    // полоска прогресса снизу
 "facts": {"price": 19, "agents_in_kit": 12, "sales": 0, "goal_per_day": 100, "day": 1, "next_day": 2},
 "end_lines": ["Who gets fired on *Day 2*?", "Comment a name", "Day 1 sales: $0", "12 AI agents: *$19*", "Link in profile"],
 "beats": [ ... ]
}
```

## Бит (одна реплика)
| поле | что делает |
|---|---|
| `set` | декорация: 30_set_openspace, 31_*, 32_set_meeting, 33_set_workshop, 34_set_archive, 35_*, 36_set_night, 37_* (`ls assets/sets`) |
| `cast` | кто на сцене и поза: `[["human", 2], ["boss", 4]]`, 1–3 персонажа, правый отражается |
| `who` | кто говорит: boss, skeptic, influencer, detective, engineer, human (Гэри) и агенты набора: chief, gatekeeper, closer, hype, accountant, fixer, coach, connector |
| `pose` | поза говорящего (1–8, у кого сколько: `assets/cast/<имя>/<имя>.json`). 2 и 3 = рот закрыт/открыт, их двигает речь |
| `say` | реплика, мат в `{скобках}`: звук по очереди (дельфин, пищалка, дельфин 2, утка) или свой `{word|quack}` |
| `fx` | звуки `[[секунда от начала реплики, "ключ"]]`: boom, boom2, whoosh, record, scratch, rimshot, camera, suspect, bambam, cash, faa, crash, slam, shok, laugh, airhorn |
| `zoom` | `punch` (наезд на говорящего), `slam` (удар с отъездом, для кадра 0) |
| `shake`, `flash` | тряска, белая вспышка |
| `stamp`, `stamp_at` | большая печать (FIRED, BANKRUPT, HIRED), `stamp_at: 0` = видна с первого кадра |
| `badge` | плашка с ценой или цифрой |
| `card` | жёлтая карточка-поворот (повторный хук) |
| `pad` | своя пауза после реплики |
| `lead` | пауза перед репликой. Сама ставится 0.15 с, если реплику открывает звук, который глушит речь (whoosh, record, scratch, camera, shok, crash). После скретча хорошо работает 0.4 |
| `endcard`, `hold` | финальная карточка с `end_lines`, длительность |

Новая декорация или состав дают переход (вжух-размытие). Рендер пишет рядом `<имя>_timeline.json` со временем каждого слова: по нему сверяется расшифровка.
