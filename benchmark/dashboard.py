from pathlib import Path
import json

def build(root,summary,stats,manifest):
    html=Path(__file__).with_name('dashboard.tpl').read_text(encoding='utf8')
    html=html.replace('DATA_HERE',json.dumps(summary,allow_nan=False,separators=(',',':'))).replace('STATS_HERE',json.dumps(stats))
    (root/'dashboard.html').write_text(html,encoding='utf8')
