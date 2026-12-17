"""Read the literal catalogue and translation data from the captured JS without running it."""
from pathlib import Path
import hashlib
import json
import re


def literal(body, start):
    """Parse JS array, object or quoted string. Do not interpret calls or expressions."""
    dec = json.JSONDecoder()
    token = re.compile(r'[\w$]+')
    def one(p):
        char = body[p]
        if char not in '[{':
            return dec.raw_decode(body, p)
        return_value = {} if char == '{' else []
        end = ']' if char == '[' else '}'
        p += 1
        while body[p] != end:
            if char == '{':
                if body[p] == '"':
                    key, p = dec.raw_decode(body, p)
                else:
                    match = token.match(body, p)
                    if not match:
                        raise ValueError('Unsupported JS near ' + body[p:p+24])
                    key, p = match.group(), match.end()
                assert body[p] == ':' and key not in return_value
                p += 1
            item, p = one(p)
            if char == '{':
                return_value[key] = item
            else:
                return_value.append(item)
            if body[p] != end:
                assert body[p] == ','
                p += 1
        return return_value, p + 1
    return one(start)


def client_data(source):
    bundle, = [x for x in source.glob('*.js') if b'industriesHubH1=' in x.read_bytes() and b'frSlug' in x.read_bytes()]
    text = bundle.read_text('utf-8')
    def data(symbol):
        marker = re.search(r'(?:var |let |,)' + symbol + r'=(?=[\[{])', text)
        result, end = literal(text, marker.end())
        assert text[end] in ',;'
        return result
    translations = data('a')
    for entry in re.finditer(r',a\.(en|fr)\.(\w+)=', text):
        lang, field = entry.groups()
        translations[lang][field], end = literal(text, entry.end())
        assert text[end] in ',;'
    tel = re.search(r'"PHONE",0,"([^"]+)","PHONE_HREF",0,"([^"]+)"', text)
    config = dict(file='site/_next/static/chunks/' + bundle.name,
                  sha256=hashlib.sha256(bundle.read_bytes()).hexdigest(),
                  PHONE=tel[1], PHONE_HREF=tel[2], routes=data('v'), slugs=data('b'))
    form_file, = [x for x in source.glob('*.js') if b'/api/quote' in x.read_bytes()]
    menu_file, = [x for x in source.glob('*.js') if b'View all' in x.read_bytes() and b'Tout voir' in x.read_bytes()]
    messages = {}
    form_code = form_file.read_text('utf-8')
    for symbol, label in [('o','submission'),('c','phone'),('d','required')]:
        marker = re.search(r',' + symbol + r'=(?=\{en:)',form_code)
        messages[label], end = literal(form_code,marker.end())
        assert form_code[end]==','
    switch = re.search(r'\?("View all"):("Tout voir")',menu_file.read_text('utf-8'))
    for n,lang in enumerate(('en','fr'),1):
        translations[lang]['formErrors']={key:value[lang] for key,value in messages.items()}
        translations[lang]['viewAll']=json.loads(switch[n])
    config['extraMessageFiles']=['site/_next/static/chunks/'+f.name for f in [form_file,menu_file]]
    output = {'navigation': config, 'translations': translations}
    for kind, index, details, images in [('product', 't','i','C'), ('application','r','n','k'),
                                         ('industry','s','d','x'), ('guide','m','h','L')]:
        records, copy, media = data(index), data(details), data(images)
        if kind == 'industry':
            for item, slug in zip(records, data('u')):
                item['slug'] = slug
        assert set(x['slug'] for x in records) == copy.keys() == media.keys() == config['slugs'][kind].keys()
        for item in records:
            slug = item['slug']
            item['paths'] = {'en': config['routes'][kind]['en']+'/'+slug,
                             'fr': config['routes'][kind]['fr']+'/'+config['slugs'][kind][slug]}
            item['image'] = media[slug]
            item['copy'] = copy[slug]
        output[kind+'s' if kind!='industry' else 'industries'] = records
    return output


if __name__ == '__main__':
    import sys
    for k, v in client_data(Path(sys.argv[1])).items():
        print(k, len(v), list(v[0].keys()) if isinstance(v, list) else list(v.keys()))
