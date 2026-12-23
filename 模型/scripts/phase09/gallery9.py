"""Compile a self-contained, local-file browser for all reviewed images."""
from paths9 import *
def generate():
    c=read(S9/'catalog9.json')
    template=(S9/'gallery9.template.html').read_text(encoding='utf8')
    html=template.replace('##DATA##',json.dumps(c,ensure_ascii=False)).replace('##FRAME##',json.dumps(read(OUT/'plan_frame.json')))
    (OUT/'index.html').write_text(html,encoding='utf8')
    log('gallery',OUT/'index.html',len(html))
if __name__=='__main__':generate()