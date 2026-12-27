"""Optional model-assisted ordering of verified laboratory review cards."""
import ipaddress, json, re, socket, http.client, ssl
from urllib.parse import urlsplit
from .optics import InputError

PROVIDERS={
    'DeepSeek':['https://api.deepseek.com','deepseek-flash'],
    'OpenAI':['https://api.openai.com/v1','gpt-4.1-mini'],
    'Gemini':['https://generativelanguage.googleapis.com/v1beta/openai','gemini-helium'],
    'Ollama':['http://127.0.0.1:11434/v1','gpt-oss:20b'],
    'Custom':['','']
}
FOCUS={'controls':'selection of controls','quality':'image quality and scale',
       'probe':'assay evidence','return':'readout completeness'}

def prompt(summary,focus):
    if not isinstance(summary,dict) or focus not in FOCUS:raise InputError('Check the review scope.')
    allowed=['images','masked','flagged','cases','pairs','alternative_changed','unstable',
             'subjects','minimum_stratum','ties_at_cut','candidates','reversals','complete_pairs','returned']
    if any(type(v) is not int or v<0 or v>100000 or k not in allowed for k,v in summary.items()):
        raise InputError('Use aggregate review counts only.')
    m=summary
    cards={
        'source':'Confirm one image scale and acquisition workflow per project. Check the original stain beside the regional map.',
        'identity':'Check specimen codes. Replicate images should contribute once to the allocation.',
        'profile':'Compare the grade ranks with their source measurements. Check the smallest stratum first.',
        'separation':'Keep tissue selection, binding affinity and measured uptake as separate endpoints.'
    }
    if m.get('flagged'):cards['field']='Inspect flagged fields for sparse tissue, extreme density or acquisition differences.'
    if m.get('masked'):cards['mask']='Compare the original and edited views. Retain the reason for each excluded field.'
    if m.get('pairs'):
        cards['pair']='Inspect the tissue fraction difference within each pair. Confirm capacity before assigning tokens.'
        cards['blind']='Keep the allocation key apart from the signal sheet. Verify tokens before unblinding.'
    if m.get('alternative_changed'):cards['scale']='Check specimens whose assignment changed under the alternate image model. Confirm magnification before allocation.'
    if m.get('unstable'):cards['leverage']='Review controls that leave their arm when a single assay participant is omitted.'
    if m.get('ties_at_cut'):cards['tie']='Check the tied boundary before interpreting the rank split. Digest order resolves numerical ties.'
    if m.get('reversals'):cards['disagreement']='Review each inversion between energy and measured affinity within the same assay.'
    if m.get('returned'):cards['missing']='Check missing positions and complete pairs before interpreting the paired signal contrast.'
    body=('Rank the three most relevant checks for '+FOCUS[focus]+'.\n'+
          'Aggregate counts: '+json.dumps(m,sort_keys=True)+'\n'+
          '\n'.join('ID='+k+' | '+v for k,v in cards.items())+'\n'+
          'Choose EXACTLY three different IDs from this allowed list: '+json.dumps(list(cards))+'.\n'+
          'Return a JSON array of three short IDs only. No descriptions. No explanation. No markdown.')
    return dict(prompt=body,cards=cards)

def route(provider,base):
    if provider not in PROVIDERS:raise InputError('Unknown provider.')
    base=PROVIDERS[provider][0] if provider!='Custom' else base
    if not isinstance(base,str) or not re.fullmatch(r'https?://[A-Za-z0-9.-]+(?::[0-9]{1,5})?(?:/[A-Za-z0-9._~-]+)*/?',base):
        raise InputError('Use a base URL without credentials, query parameters or fragments.')
    url=urlsplit(base)
    host=url.hostname
    try: port=url.port
    except ValueError: raise InputError('Check the port number.') from None
    if port==0:raise InputError('Check the port number.')
    path=url.path.rstrip('/')
    if '..' in path or path.endswith('/chat/completions'):
        raise InputError('Provide a base URL such as https://example.org/v1. The chat route is added automatically.')
    local=host in ('127.0.0.1','localhost')
    if not local and url.scheme!='https':raise InputError('Remote providers require HTTPS.')
    if not local:
        addresses=socket.getaddrinfo(host,port or 443,type=socket.SOCK_STREAM)
        if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global for a in addresses):
            raise InputError('Use a public HTTPS provider or the loopback interface.')
    return url,local,path+'/chat/completions'

def ask(data):
    package=prompt(data['summary'],data['focus'])
    provider=data.get('provider')
    model=data.get('model','')
    if not isinstance(model,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:/-]{0,149}',model):
        raise InputError('Check the model ID.')
    key=data.get('key','')
    if not isinstance(key,str) or not re.fullmatch(r'[!-~]{0,500}',key):
        raise InputError('Check the key for whitespace or invalid characters.')
    try:
        u,local,path=route(provider,data.get('base'))
        if not key and not local:raise InputError('Enter your provider key for this request.')
        blob={'model':model,'messages':[{'role':'user','content':package['prompt']}]}
        if provider=='DeepSeek':blob['thinking']={'type':'disabled'}
        headers={'Content-Type':'application/json','Accept':'application/json','User-Agent':'Tianhao/1'}
        if key:headers['Authorization']='Bearer '+key
        host='127.0.0.1' if u.scheme=='http' and local else u.hostname
        connector=http.client.HTTPSConnection if u.scheme=='https' else http.client.HTTPConnection
        conn=connector(host,u.port,timeout=55)
        try:
            conn.request('POST',path,body=json.dumps(blob).encode('utf8'),headers=headers)
            response=conn.getresponse()
            if response.status!=200:
                msg={401:'Verify the API key.',403:'Check permissions.',404:'Check the provider base URL and model.',
                     429:'Check the account limit and try again later.'}.get(response.status,'Check the provider and model settings.')
                raise InputError(f'Provider HTTP {response.status}. {msg}')
            raw=response.read(262145)
        finally:conn.close()
    except InputError:raise
    except (socket.timeout,TimeoutError):
        raise InputError('Provider timed out. Check the connection or model load time.') from None
    except Exception:
        raise InputError('Could not reach the provider. Check the base URL, TLS and network.') from None
    try:
        result=json.loads(raw)['choices'][0]['message']['content'].strip()
        result=re.sub(r'^```(?:json)?\s*|\s*```$','',result)
        if re.fullmatch(r'\[\s*[a-z]+\s*,\s*[a-z]+\s*,\s*[a-z]+\s*\]',result):
            ids=[s.strip() for s in result[1:-1].split(',')]
        else:
            ids=json.loads(result)
        if not isinstance(ids,list) or len(ids)!=3 or len(set(ids))!=3 or any(i not in package['cards'] for i in ids):raise ValueError
    except Exception:raise InputError('The reply did not contain three valid card IDs. No output was applied.') from None
    return {'cards':[package['cards'][i] for i in ids],'ids':ids}

