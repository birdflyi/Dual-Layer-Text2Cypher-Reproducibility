import re
from public_identity_binding_trial import bind as first_bind

peer = re.compile(r'\b(?:same|similar|identical)\b[^?.!]{0,100}\b(?:as|from which|to)\b|\bshar(?:e|es|ed|ing)\b[^?.!]{0,100}\bwith\b',re.I)

def bind(query,question,candidates):
    if peer.search(question):return query
    return first_bind(query,question,candidates)
