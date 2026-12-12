"""Verify authentication, voice discovery, progress and WAV transfer on loopback, without loading weights."""
from contextlib import ExitStack
from pathlib import Path
from threading import Thread
from time import monotonic,sleep
from unittest.mock import patch
from urllib.request import build_opener,ProxyHandler,Request
from urllib.error import HTTPError
from uuid import uuid4
import json
import struct
import wave

from library import OUTPUTS,write_json
from mobile_server import Gateway

server=Gateway(('127.0.0.1',0))
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}'
opener=build_opener(ProxyHandler({}))
def call(path,body=None,authorized=True):
    headers={'Content-Type':'application/json'}
    if authorized:headers['Authorization']='Bearer '+server.token
    return opener.open(Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers=headers),timeout=5)

def fake_synthesis(text,voice,seed,split,preset,delivery,**options):
    progress=options['progress_callback']
    progress(.25,'正在本地合成','测试任务，不加载模型。')
    out=OUTPUTS/('mobile-transport-check-'+uuid4().hex[:8]);out.mkdir()
    file=out/'test.wav'
    with wave.open(str(file),'wb') as stream:
        stream.setparams((1,2,24000,0,'NONE','not compressed'));stream.writeframes(b''.join(struct.pack('<h',1000 if i%30<15 else -1000) for i in range(2400)))
    progress(.95,'WAV 已保存','正在写入测试报告。')
    report=out/'report.json';metrics={'text':text,'file':file.name,'fixture':True};write_json(report,{'rows':[metrics]})
    return str(file),metrics,str(report)

try:
    try:call('/api/voices',authorized=False);raise AssertionError('Unauthenticated voice discovery allowed')
    except HTTPError as error:assert error.code==401
    voices=json.load(call('/api/voices'));assert isinstance(voices['voices'],list)
    with ExitStack() as stack:
        stack.enter_context(patch('mobile_server.index',return_value={'voices':[{'id':'yue_fixture','name':'测试音色','status':'draft'}]}))
        stack.enter_context(patch('engine.preflight',return_value={'synthesis_ready':True,'missing':[],'available_gib':5,'minimum_gib':4.4}))
        stack.enter_context(patch('webui.synthesize',side_effect=fake_synthesis))
        try:call('/api/jobs',{'text':'你好','voice_id':'yue_fixture'});raise AssertionError('Draft not explicitly allowed')
        except HTTPError as error:assert error.code==400
        job=json.load(call('/api/jobs',{'text':'你好','voice_id':'yue_fixture','allow_draft':True}))['id']
        deadline=monotonic()+10
        while monotonic()<deadline:
            state=json.load(call('/api/jobs/'+job))
            if state['status']=='done':break
            sleep(.05)
        assert state['status']=='done' and state['percent']==100,state
        audio=call('/api/jobs/'+job+'/audio').read();assert audio[:4]==b'RIFF' and audio[8:12]==b'WAVE'
        assert 'audio' not in state and 'report' not in state
    result={'authentication_verified':True,'voice_discovery_verified':True,'draft_opt_in_verified':True,'job_progress_verified':True,'wav_transfer_verified':True,'real_local_model_inference_tested':False}
    write_json(Path('runtime/mobile-gateway-verification.json'),result);print(json.dumps(result))
finally:
    server.shutdown();server.server_close()
