# -*- coding: utf-8 -*-
"""Сборка единого HTML-файла финальной демонстрации из двух исходных визуализаций.

Подход: основной стенд остаётся как есть; содержимое вспомогательного файла
подробной трассировки переносится дословно (его <style>, секции <body> и
<script>) в изолированный контейнер с префиксом классов .pmx, чтобы элементы
были доступны в одном файле без переключения между двумя файлами.
"""
import io, re, os

BASE = "/workspace/Финальная презентация"
MAIN = os.path.join(BASE, "it_infrustructure_management_1_обновленная_ПР5_с_трассировкой.html")
AUX  = os.path.join(BASE, "it_infrastructure_management_1_подробная_трассировка_mermaid.html")
OUT  = os.path.join(BASE, "Финальная_демонстрация_ПР5_объединенный_стенд.html")

def read(p):
    with io.open(p, encoding="utf-8") as f:
        return f.read()

main = read(MAIN)
aux  = read(AUX)

# ---------- 1. Вспомогательный файл: style / body / script ----------
m = re.search(r"<style>(.*?)</style>", aux, re.S)
assert m, "aux style not found"
aux_style = m.group(1)

m = re.search(r"<body>(.*?)</body>", aux, re.S)
assert m, "aux body not found"
aux_body = m.group(1)

# mermaid loader (module script) — берём дословно из head
m = re.search(r"(<script type=\"module\">.*?</script>)", aux, re.S)
assert m, "aux mermaid loader not found"
mermaid_loader = m.group(1)

# основной скрипт вспомогательного файла — последний <script> ... </script> перед </body>
scripts = re.findall(r"<script>(.*?)</script>", aux_body, re.S)
assert scripts, "aux main script not found"
aux_script = scripts[-1]
aux_body_no_script = aux_body.replace(scripts[-1], "", 1)
aux_body_no_script = re.sub(r"<script>\s*</script>", "", aux_body_no_script)
# убираем фоновый div (основной файл имеет свой фон)
aux_body_no_script = aux_body_no_script.replace('<div class="bg"></div>', "")

# iframe на внешний файл заменяем подсказкой + скрытым iframe (путь может быть недоступен)
def fix_iframe(html):
    def repl(mo):
        tag = mo.group(0)
        note = '<div class="empty">Подробное описание пяти улучшений находится во внешнем файле «ПР5_подробное_описание_пяти_улучшений.html» (папка ПР5-финальная версия).</div>'
        return note + tag.replace('class="detail-frame"', 'class="detail-frame"')
    return re.sub(r'<iframe class="detail-frame"[^>]*></iframe>', repl, html)

aux_body_no_script = fix_iframe(aux_body_no_script)

# ---------- 2. Префиксация CSS вспомогательного файла (токенайзер) ----------
def strip_css_comments(css):
    return re.sub(r"/\*.*?\*/", " ", css, flags=re.S)

def tokenize(css):
    toks, i, n = [], 0, len(css)
    while i < n:
        c = css[i]
        if c in " \t\r\n":
            j = i
            while j < n and css[j] in " \t\r\n":
                j += 1
            toks.append(("ws", css[i:j])); i = j
        elif c == "@":
            j = i + 1
            while j < n and (css[j].isalnum() or css[j] == "-"):
                j += 1
            toks.append(("@", css[i:j])); i = j
        elif c == ".":
            j = i + 1
            while j < n and (css[j].isalnum() or css[j] in "-_\\"):
                j += 1
            toks.append(("id", css[i:j])); i = j
        elif c in "{};>:,~*+()=/\"'!&":
            toks.append((c, c)); i += 1
        elif c == "[":
            j = css.index("]", i); toks.append(("attr", css[i:j+1])); i = j + 1
        else:
            j = i
            while j < n and css[j] not in ' \t\r\n{};>:",\'[]()=!&@.':
                j += 1
            toks.append(("id", css[i:j])); i = j
    return toks

def prefix_selector(sel_toks, pfx):
    s = "".join(t for k, t in sel_toks if k != "ws").lower()
    if s == "*":
        return pfx + " *"
    if s in ("html", "body"):
        return pfx
    if s.startswith("html ") or s.startswith("body "):
        return pfx + " " + s.split(" ", 1)[1]
    return pfx + " " + s

def prefix_block(toks, pfx):
    out, i, n = [], 0, len(toks)
    def emit_until(stop):
        nonlocal i
        seg = []
        while i < n and toks[i][0] not in stop:
            seg.append(toks[i]); i += 1
        return seg
    def read_balanced():
        # читает токены, включая вложенные {}-блоки; возвращает текст
        nonlocal i
        depth = 0; seg = []
        while i < n:
            k = toks[i][0]
            if k == "{":
                depth += 1
            elif k == "}":
                if depth == 0:
                    i += 1
                    break
                depth -= 1
            seg.append(toks[i]); i += 1
        return "".join(t for _, t in seg)
    while i < n:
        kind, val = toks[i]
        if kind == "ws":
            i += 1; continue
        if kind == "@":
            head = [toks[i]]; i += 1
            while i < n and toks[i][0] not in ("{", ";"):
                head.append(toks[i]); i += 1
            pre = "".join(t for _, t in head).strip()
            name = pre.split("{")[0].split()[0].lower()
            if i < n and toks[i][0] == "{":
                i += 1
                body = read_balanced()
                if name.startswith("@keyframes") or name.startswith("@-webkit-keyframes"):
                    out.append(pre + "{" + body + "}")   # keyframes — без префиксации
                elif name.startswith("@if") or name.startswith("@else"):
                    out.append(pre + "{" + body + "}")   # препроцессорные — как есть
                else:
                    out.append(pre + "{" + prefix_css(body, pfx) + "}")
            else:
                if i < n and toks[i][0] == ";":
                    i += 1
                out.append(pre + ";")
            continue
        # обычное правило: селектор до { или声明ы до ;
        if kind in ("id", "attr", "str", "*", ":", ">", "+", "~", "."):
            seg = emit_until({";", "{"})
            if i < n and toks[i][0] == "{":
                i += 1
                decls = emit_until({"}"})
                if i < n: i += 1
                sel = prefix_selector(seg, pfx)
                out.append(sel + "{" + "".join(t for _, t in decls) + "}")
            else:
                out.append("".join(t for _, t in seg))
        else:
            # запятая, скобка и пр. — часть селекторного списка; читаем до { или ;
            seg = emit_until({";", "{"})
            if i < n and toks[i][0] == "{":
                i += 1
                decls = emit_until({"}"})
                if i < n: i += 1
                sel = prefix_selector(seg, pfx)
                out.append(sel + "{" + "".join(t for _, t in decls) + "}")
            else:
                out.append("".join(t for _, t in seg))
    return "".join(out)

def head_txt(head):
    return "".join(t for _, t in head).strip()

def prefix_css(css, pfx=".pmx"):
    return prefix_block(tokenize(strip_css_comments(css)), pfx)

prefixed_aux_style = prefix_css(aux_style)

scope_vars = """
.pmx{--bitumen:#070c10;--bitumen2:#0b1319;--surface:#101d25;--surface2:#162b35;--overlay:#1d3a46;--line:#22404c;--line2:#2f5b6c;--bone:#ece6da;--dim:#a9b6bb;--muted:#7d8f96;--teal:#10d9c4;--flare:#ff9d1c;--alarm:#ff3b30;--electric:#3d7bff;--acid:#b6f24a;--violet:#a06bff;--info:#4cc9ff;--sh:0 18px 46px rgba(0,0,0,.55);--disp:'Barlow Condensed','Arial Narrow',system-ui,sans-serif;--body:'IBM Plex Sans',system-ui,sans-serif;--mono:'IBM Plex Mono',ui-monospace,Menlo,monospace;color:var(--bone);font-family:var(--body)}
.pmx .top{position:static;height:auto}
.pmx .layout{max-width:none;margin:0;padding:0;grid-template-columns:minmax(0,1fr)}
.pmx .side{display:none}
.pmx .chart-tooltip{position:absolute}
.pmx #dynamics .chart-controls{position:static;top:auto}
.pmx #processes .process-tabs-slot{position:static;top:auto}
.pmx .page-hidden{display:none!important}
.pmx section.hero{margin-top:0}
#pmx-detail:not(.on){display:none}
"""

# ---------- 3. Адаптация JS вспомогательного файла ----------
old_scroll = "window.scrollTo({top:0,behavior:'smooth'})"
assert old_scroll in aux_script
aux_script_adapted = aux_script.replace(
    old_scroll,
    "if(document.getElementById('pmx-detail')?.classList.contains('on')){const el=document.getElementById(id);if(el)el.scrollIntoView({behavior:'smooth',block:'start'})}"
)
aux_script_adapted = aux_script_adapted.replace(
    "function esc(s){return String(s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]))}",
    "function esc(s){return String(s).replace(/[&<>\"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;'}[c]))}"
)

# ---------- 4. Вставка в основной файл ----------
head_anchor = "</head>"
assert head_anchor in main
main = main.replace(
    head_anchor,
    mermaid_loader + "\n<style id=\"pmx-style\">\n" + prefixed_aux_style + "\n" + scope_vars + "\n</style>\n</head>",
    1,
)

nav_old = '<a href="#commission">Комиссия</a>'
assert nav_old in main
nav_new = ('<a href="#pmx-scenarios">Сценарии·Лебеди</a><a href="#pmx-traceability">Mermaid</a>'
           '<a href="#pmx-dynamics">Динамика</a>' + nav_old)
main = main.replace(nav_old, nav_new, 1)

corridor_anchor = '<section id="corridor">'
assert corridor_anchor in main
toggle_html = """<!-- ================= ПОДРОБНАЯ ТРАССИРОВКА (перенесена из второй визуализации) ================= -->
<section id="pmx-open">
  <div class="sh rev"><span class="n">＋</span><h2>Подробная трассировка, сценарии и динамика</h2>
    <p>Ниже расположены разделы второй визуализации — «Сценарии и лебеди», гипотезы ПР2, улучшения ПР5, Mermaid-диаграммы процессов, трассировка и динамика метрик за 6 месяцев. Элементы перенесены без изменений: всё нужно для рассказа доступно в одном файле.</p></div>
  <div class="panel pad rev" style="display:flex;gap:10px;flex-wrap:wrap;align-items:center">
    <button class="btn pri" id="pmxToggle" aria-expanded="false" aria-controls="pmx-detail">Показать подробную трассировку ▾</button>
    <span class="mut sm2">Для основной защиты достаточно показать одну полную цепочку, например G1 → U1 → P1.</span>
  </div>
</section>
"""
main = main.replace(corridor_anchor, toggle_html + corridor_anchor, 1)

close_block = """
<div style="margin-top:14px;text-align:right"><button class="btn sm gh" id="pmxCollapse">Свернуть подробную трассировку ▴</button></div>
"""
pmx_section = (
    '\n<!-- ================= ОБЪЕДИНЁННЫЙ БЛОК ВСПОМОГАТЕЛЬНОЙ ВИЗУАЛИЗАЦИИ ================= -->\n'
    '<div id="pmx-detail" class="pmx">\n'
    + aux_body_no_script.strip() + "\n"
    + close_block +
    "</div>\n"
)
main = main.replace("</main>", pmx_section + "</main>", 1)

bridge = """
<script>
(function(){
  const detail=document.getElementById('pmx-detail');
  const btn=document.getElementById('pmxToggle');
  const collapse=document.getElementById('pmxCollapse');
  let initialized=false;
  function open(scroll){
    detail.classList.add('on');btn.setAttribute('aria-expanded','true');
    requestAnimationFrame(()=>{
      if(!initialized){
        initialized=true;
        try{renderScenarios();initScenarioLinks();render()}catch(e){console.error(e)}
        try{initDynamics()}catch(e){console.error(e)}
        try{jump(currentPage,false)}catch(e){console.error(e)}
      }else{
        try{renderProcessMermaid();renderMermaid()}catch(e){console.error(e)}
      }
      if(scroll!==false)document.getElementById('pmx-open').scrollIntoView({behavior:'smooth',block:'start'});
    });
  }
  btn.addEventListener('click',()=>open());
  collapse.addEventListener('click',()=>{detail.classList.remove('on');btn.setAttribute('aria-expanded','false');
    document.getElementById('pmx-open').scrollIntoView({behavior:'smooth',block:'start'})});
  document.querySelectorAll('a[href^="#pmx-"]').forEach(a=>a.addEventListener('click',e=>{
    e.preventDefault();open(false);
    const target=a.getAttribute('href').slice(1).replace('pmx-','');
    setTimeout(()=>{
      const el=document.getElementById(target)||document.getElementById(a.getAttribute('href').slice(1));
      if(el){try{jump(target,false)}catch(err){}
        if(target==='traceability'){renderTrace&&renderTrace();renderMermaid&&renderMermaid()}
        if(target==='scenarios'){renderScenarios&&renderScenarios()}
        if(target==='dynamics'){renderDynamics&&renderDynamics()}
        el.scrollIntoView({behavior:'smooth',block:'start'})}
    },80);
  }));
})();
</script>
"""

aux_final_script = "<script>\n/* ==== Перенесённый код вспомогательной визуализации (без изменений, кроме адаптации скролла) ==== */\n" + aux_script_adapted + "\n</script>\n" + bridge

main = main.replace("</body>", aux_final_script + "</body>", 1)

with io.open(OUT, "w", encoding="utf-8") as f:
    f.write(main)

print("written:", OUT, len(main), "bytes")
