import pathlib,json
P=pathlib.Path(__file__).resolve().parent
data=json.loads((P/'catalog.json').read_text());s=(P/'shell.html').read_text().replace('__CATALOG_JSON__',json.dumps(data,ensure_ascii=False).replace('<','\\u003c')).replace('__APP_JS__',(P/'ui.js').read_text())
(P/'index.html').write_text(s,encoding='utf8')
