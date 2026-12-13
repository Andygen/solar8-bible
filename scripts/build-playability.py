"""Rebuild the dated campaign report and its entry points from the public CSV."""
import csv
import json
from html import escape as esc
from pathlib import Path
from bs4 import BeautifulSoup as Soup

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
BASELINE = 'assets/playability/results-2026-12-14.csv'
SOURCE = 'assets/playability/results-2026-12-14-retest.csv'
DIFFICULTY = ['easy', 'normal', 'hard']
LEVELS = ['Лёгкая', 'Обычная', 'Сложная']
WORLDS = ['Меркурий', 'Венера', 'Земля', 'Марс',
          'Юпитер', 'Сатурн', 'Уран', 'Нептун']
IDLE = {'loss': 'Поражение', 'waiting_for_approach': 'Нужно сблизиться',
        'zero_scan_progress': 'Сканирование не началось'}
SECTIONS = [('overview', 'Проверка кампании'), ('pace', 'Темп полёта'),
            ('results', 'Все миссии'), ('bosses', 'Восемь боссов'),
            ('gallery', 'Кадры из игры'),
            ('method', 'Условия проверки'), ('references', 'Ориентиры')]

def parse(text):
    return Soup(text, 'html.parser')

def duration(seconds):
    return f'{seconds // 60}:{seconds % 60:02d}'

with (ROOT / SOURCE).open(encoding='utf-8-sig', newline='') as stream:
    rows = list(csv.DictReader(stream))
with (ROOT / BASELINE).open(encoding='utf-8-sig', newline='') as stream:
    baseline = list(csv.DictReader(stream))
assert [(r['mission'],r['difficulty']) for r in rows] == [(r['mission'],r['difficulty']) for r in baseline]
missions = {}
for row in rows:
    missions.setdefault(row['mission'], []).append(row)
assert list(missions) == [f'{planet}-{level}' for planet in range(1,9) for level in range(1,6)]
assert all([r['difficulty'] for r in results] == DIFFICULTY for results in missions.values())
assert all(r['outcome'] == 'win' and r['stationary_check'] in IDLE for r in rows)

summaries = []
comparison = []
for key, label in zip(DIFFICULTY, LEVELS):
    flights = [r for r in rows if r['difficulty'] == key]
    earlier = [r for r in baseline if r['difficulty'] == key]
    def total(field, sample=flights):
        return sum(int(r[field]) for r in sample)
    cells = []
    for metric in ['seconds','hull_damage','stars']:
        fmt = duration if metric == 'seconds' else str
        cells.append(f'<td>{fmt(total(metric, earlier))} → <b>{fmt(total(metric))}</b></td>')
    comparison.append(f'<tr><th scope="row">{label}</th>{"".join(cells)}</tr>')
    clean = sum(int(r['hull_damage']) == 0 for r in flights)
    summaries.append(f'<tr><th scope="row">{label}</th><td>{duration(total("seconds"))}</td>'
                     f'<td>{total("targets")}</td><td>{clean} / 40</td><td>{total("stars")} / 120</td></tr>')

# Both segments use the same time scale, from 0 to the longest of the four revised flights.
previous = {'1-4': 37, '2-2': 42, '2-4': 37, '4-2': 39}
longest = max(int(missions[k][1]['seconds']) for k in previous)
chart = []
for mission, before in previous.items():
    now = int(missions[mission][1]['seconds'])
    chart.append(f'<li><b>{mission}</b><span aria-hidden="true"><i style="width:{100*now/longest:.1f}%">'
                 f'<u style="width:{100*before/now:.1f}%"></u></i></span><strong>{before} → {now}</strong></li>')

def result_cell(row, level):
    stars = int(row['stars'])
    return (f'<td><span class="mode">{level}</span><b>{duration(int(row["seconds"]))}</b>'
            f'<small><span>Цели</span> {row["targets"]}</small>'
            f'<small><span>Урон</span> {row["hull_damage"]}</small>'
            f'<span class="earned">{"★"*stars}{"·"*(3-stars)}</span></td>')

table = []
for code, results in missions.items():
    normal = results[1]
    hard_loss = results[2]['prior_loss_seconds']
    assert len({r['stationary_check'] for r in results}) == 1
    cells = ''.join(result_cell(r, label) for r, label in zip(results, LEVELS))
    badge = '<em>Смена тактики</em>' if hard_loss else ''
    table.append(f'<tr data-world="{code[0]}" data-retry="{int(bool(hard_loss))}">'
                 f'<th scope="row"><a href="scenario.html#mission-{code}">{code} <span>{esc(normal["title_ru"])}</span></a>'
                 f'{badge}</th>{cells}<td>{esc(normal["note_ru"])}</td>'
                 f'<td><span class="mode">Без движения</span>{IDLE[normal["stationary_check"]]}</td></tr>')
options = ''.join(f'<option value="{i}">{w}</option>' for i, w in enumerate(WORLDS,1))
screens = [('venus-2-4', '2-4', 'Радиосвязь не закрывает узлы'),
           ('jupiter-5-4', '5-4', 'Прогресс сканирования и бонус'),
           ('neptune-8-2', '8-2', 'Кольца отсчитывают паузу сети'),
           ('neptune-8-5', '8-5', 'Цели и сложность на паузе')]
bosses = [
    'Меркурий · фаза 1. Два веера расходятся под разными углами, затем наступает пауза.',
    'Венера · фаза 2. Шесть разрядов с крыльев отклоняются в грозовом потоке.',
    'Земля · фаза 1. Четыре модуля одновременно накрывают отмеченную точку.',
    'Марс · фаза 3. Семь шестерён идут по прямым дорожкам. В следующем залпе проход сместится.',
    'Юпитер · фаза 2. Два потока огня изгибаются в вихре.',
    'Сатурн · фаза 2. Вращающееся кольцо выпускает осколки, оставляя широкий проход.',
    'Уран · фаза 3. Из разломов слева и справа по очереди вылетают пять стрел.',
    'Нептун · фаза 2. Три узла создают перекрёстный огонь, затем по центру проходит импульс.',
]

def gallery(captures):
    photos = []
    for name, code, caption in captures:
        image = f'assets/playability/{name}.png'
        assert (ROOT / image).is_file()
        photos.append(f'<figure><a href="{image}"><img src="{image}" alt="{caption}" loading="lazy"/></a>'
                      f'<figcaption><b>{code}</b> · <span>{caption}</span></figcaption></figure>')
    return ''.join(photos)

boss_gallery = gallery((f'boss-{i}-5', f'{i}-5', caption) for i, caption in enumerate(bosses, 1))

# Borrow the same header, search and footer controls used by the soundtrack page.
page = parse((ROOT / 'music.html').read_text(encoding='utf8'))
page.title.string = 'SOLAR 8 // Проверка кампании · 14.12.2026'
page.head.select_one('meta[name=description]')['content'] = 'Автоматическая проверка 40 миссий SOLAR 8 на трёх уровнях сложности. Время, урон и звёзды для каждого вылета.'
page.body['class'] = ['document-page', 'playability']
for tag in page.select('script[src*="music.js"],link[href*="music.css"]'):
    tag.decompose()
page.head.append(parse('<link rel="stylesheet" href="assets/playability.css"/><script src="assets/playability.js" defer></script>'))
nav = page.select_one('.side nav')
nav.clear()
nav.append(parse(''.join(f'<a href="#{key}">{label}</a>' for key, label in SECTIONS)))
page.main.clear()
page.main.append(parse(f"""
<section id="overview">
<div class="kicker">SOLAR 8 &nbsp; / &nbsp; 14.12.2026 &nbsp; / &nbsp; <span>Автоматическая проверка</span></div>
<h1>Проверка кампании</h1>
<p class="intro">После обновления атак боссов автопилот прошёл все 40 миссий на каждой из трёх сложностей. В пяти вылетах на высокой сложности ему пришлось сменить тактику.</p>
<p class="stamp">Повторная проверка 14 декабря 2026 года. Ниже можно сравнить обе серии вылетов и скачать результаты каждой.</p>
<div class="metrics">
<div><strong>120 / 120</strong><span>Пройдено сочетаний миссий и сложности</span></div>
<div><strong>{duration(sum(int(r['seconds']) for r in rows if r['difficulty']=='normal'))}</strong><span>Сумма победных вылетов на обычной сложности</span></div>
<div><strong>0 / 102</strong><span>Победы в бою без движения</span></div>
</div>
<p class="fine">Ещё в 18 проверках неподвижный корабль не смог начать сканирование. Их считали отдельно от боевых вылетов.</p>
<a class="jump" href="#results">К результатам 40 миссий ↓</a>
<a class="jump" href="#bosses">К атакам боссов ↓</a>
</section>
<section id="pace">
<h2>Темп полёта</h2>
<p>Короткие миссии получили дополнительные атаки и новые действия. На Марсе в 4-2 после отключения линий прибывает подкрепление. Число целей выросло с 13 до 44.</p>
<div class="chart"><h3>Обычная сложность · секунды до и после изменений</h3>
<ul>{''.join(chart)}</ul></div>
<p>Пролёт мимо игрока больше не отнимает щит. Реле и транспорты по-прежнему нуждаются в защите. С Юпитера одна бонусная звезда связана с механикой миссии, вторая требует сохранить корпус.</p>
<table class="totals comparison">
<caption>До и после обновления атак боссов</caption>
<thead><tr><th scope="col">Режим</th><th scope="col">Время</th><th scope="col">Урон корпусу</th><th scope="col">Звёзды</th></tr></thead>
<tbody>{''.join(comparison)}</tbody></table>
<p class="fine">Слева от стрелки указана сумма за 40 победных вылетов в первой проверке, справа — в повторной. На обычной сложности время изменилось всего на четыре секунды, а суммарный урон корпусу вырос с 4 до 7.</p>
<a class="jump" href="{BASELINE}" download>Архив первой проверки · CSV</a>
<table class="totals">
<caption>Повторная проверка · победные вылеты</caption>
<thead><tr><th scope="col">Режим</th><th scope="col">Минуты</th><th scope="col">Цели</th><th scope="col">Целый корпус</th><th scope="col">Звёзды</th></tr></thead>
<tbody>{''.join(summaries)}</tbody></table>
<p class="fine">Счётчик игры включает разные виды целей, в том числе боссов. Значения времени указаны в минутах и секундах.</p>
</section>
<section id="results">
<h2>Все миссии</h2>
<p>Для каждой сложности показаны время до победы, число целей, урон корпусу и звёзды. В последнем столбце приведён результат проверки без движения. Он совпал во всех режимах.</p>
<p class="stamp">Спойлеры. Ниже раскрываются условия миссий. Номер и название открывают соответствующую сцену в сценарии.</p>
<div class="controls"><div id="filters" hidden>
<label><span class="sr-only">Планета</span><select id="planet"><option value="">Все планеты</option>{options}</select></label>
<label><input id="retry" type="checkbox"/> Только со сменой тактики</label>
<output for="planet retry" id="shown" aria-live="polite"></output></div>
<a href="{SOURCE}" download>Повторная проверка · CSV</a></div>
<p id="empty" hidden>Для этой планеты нет вылетов со сменой тактики. Снимите отметку или выберите другую планету.</p>
<div class="records" tabindex="0" role="region" aria-label="Результаты по миссиям">
<table><thead><tr><th scope="col">Миссия</th>{''.join(f'<th scope="col">{s}</th>' for s in LEVELS)}
<th scope="col">Особенность или бонус</th><th scope="col">Без движения</th></tr></thead>
<tbody>{''.join(table)}</tbody></table></div>
</section>
<section id="bosses"><h2>Восемь боссов</h2>
<p class="stamp">Спойлеры. Галерея показывает финальные бои всех восьми глав.</p>
<p>Для сравнения атак мы воспроизвели в игре по одной фазе каждого боя. Кадры постановочные. Нажмите на снимок, чтобы увидеть его целиком.</p>
<div class="captures">{boss_gallery}</div></section>
<section id="gallery"><h2>Кадры из игры</h2>
<p>Архив первой проверки. Интерфейс и постановочные игровые ситуации в русской версии до обновления атак боссов.</p>
<div class="captures">{gallery(screens)}</div></section>
<section id="method"><h2>Условия проверки</h2>
<p>Godot 4.7.2, поле 720 × 1280, шаг симуляции 1/60 секунды. Автопилоты знают маршруты и расположение угроз. Включены обычный урон, столкновения и подбор бонусов. Постоянные улучшения отключены. Время меню, загрузки, диалоги между вылетами и неудачные попытки в итоговую длительность не входят.</p>
<p>В повторной проверке из 102 вылетов без манёвров 93 завершились поражением, в 9 случаях корабль не приблизился к цели. В 18 отдельных проверках зоны сканирования за 165 секунд не достигли стартовой точки. С полной прокачкой на лёгкой сложности без движения провели ещё 34 вылета в первой серии и 14 в главах 5–8 во второй. Побед не было.</p>
<h3>Что проверить с игроками</h3>
<p>До обновления на высокой сложности смена тактики понадобилась в 5-4, 6-1 и 6-3. При повторной проверке таких миссий стало пять. В 5-4, 6-2, 6-3, 6-4 и 7-4 победный вылет занял 72, 94, 70, 65 и 100 секунд соответственно. Важно проверить, успевают ли игроки заметить проход во льду, выйти из зоны сканирования и распознать направление атаки.</p>
<p>Тесты показывают, что миссии проходимы. Они не измеряют процент побед игроков, задержку управления или нагрев телефона. Интерфейс проверялся в окнах 360 × 640 и 390 × 844.</p></section>
<section id="references"><h2>Ориентиры</h2>
<ul>
<li><a href="https://store.steampowered.com/app/667600/Sky_Force_Reloaded/">Sky Force Reloaded</a> · <span>Задачи для повторных вылетов. В SOLAR 8 можно сразу выбрать любую из трёх сложностей.</span></li>
<li><a href="https://store.steampowered.com/app/450950/Danmaku_Unlimited_3/">Danmaku Unlimited 3</a> · <span>Смена состояния снарядов. В 8-2 кольцо показывает, когда остановленные снаряды снова станут опасны.</span></li>
<li><a href="https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/109">XAG 109</a> / <a href="https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/102">XAG 102</a> · <span>Цели доступны на паузе. Тёмная подложка помогает читать текст на светлом фоне.</span></li>
<li><a href="https://developer.android.com/guide/topics/ui/accessibility/views/apps-views?hl=en">Android</a> · <span>Для зоны касания рекомендовано 48 × 48 dp. Область кнопки паузы увеличена до 112 × 96 единиц игры. Её фактический размер зависит от устройства.</span></li>
</ul></section>"""))
(ROOT / 'playability.html').write_text(str(page), encoding='utf8')

home = ROOT / 'index.html'
index = parse(home.read_text(encoding='utf8'))
for old in index.select('#production .playability-link'):
    old.decompose()
index.select_one('#production > .head').insert_after(parse(
    '<a class="read-scenario playability-link" href="playability.html">'
    'Проверка кампании · 40 миссий на трёх сложностях · 14.12.2026 →</a>'))
home.write_text(str(index), encoding='utf8')

search = ASSETS / 'search-index.json'
entries = [e for e in json.loads(search.read_text(encoding='utf8')) if not e['url'].startswith('playability.html')]
for key, title in SECTIONS:
    entries.append(dict(title=title, page='SOLAR 8 / 14.12.2026', url='playability.html#'+key,
                        text=page.find(id=key).get_text(' ',strip=True)))
search.write_text(json.dumps(entries,ensure_ascii=False,separators=(',',':')),encoding='utf8')
print('Campaign report: 40 missions, 120 successful flights and a separate stationary control.')
