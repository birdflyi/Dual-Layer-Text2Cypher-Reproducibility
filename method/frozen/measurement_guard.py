"""Public read guard: ordinary scoped subqueries are allowed; EXPLAIN must confirm read type."""
import re


class ReadOnlyViolation(ValueError):
    pass


def read_query(query):
    if not isinstance(query, str) or not query.strip() or len(query) > 50000:
        raise ReadOnlyViolation('Expected one bounded Cypher string')
    masked = []
    i = 0
    while i < len(query):
        if query.startswith('//', i):
            end = query.find('\n', i)
            i = len(query) if end < 0 else end
            masked.append(' ')
        elif query.startswith('/*', i):
            end = query.find('*/', i + 2)
            if end < 0:
                raise ReadOnlyViolation('Unclosed comment')
            i = end + 2
            masked.append(' ')
        elif query[i] in "'\"`":
            quote = query[i]
            i += 1
            while i < len(query):
                if query[i] == '\\' and quote != '`':
                    i += 2
                elif query[i] == quote:
                    i += 1
                    if i < len(query) and query[i] == quote:
                        i += 1
                    else:
                        break
                else:
                    i += 1
            else:
                raise ReadOnlyViolation('Unclosed literal/identifier')
            masked.append(' quoted ')
        else:
            masked.append(query[i])
            i += 1
    text = ''.join(masked)
    if ';' in text.strip().rstrip(';') or text.count(';') > 1:
        raise ReadOnlyViolation('Multiple statements are not allowed')
    forbidden = {'CREATE', 'MERGE', 'DELETE', 'DETACH', 'SET', 'REMOVE', 'DROP',
                 'LOAD', 'FOREACH', 'GRANT', 'DENY', 'REVOKE', 'TERMINATE',
                 'ALTER', 'START', 'STOP', 'USE'}
    tokens = list(re.finditer(r'[A-Za-z_][A-Za-z0-9_]*|[^\s]', text))
    bound_names = set()
    for index in range(1, len(tokens) - 1):
        if tokens[index - 1].group().upper() == 'AS' and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', tokens[index].group()):
            bound_names.add(tokens[index].group().upper())
        if (tokens[index - 1].group() in ('(', '[')
                and (tokens[index + 1].group() in (':', ')', ']', '*')
                     or tokens[index + 1].group().upper() == 'IN')
                and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', tokens[index].group())):
            bound_names.add(tokens[index].group().upper())
    for index, token in enumerate(tokens):
        previous = tokens[index - 1].group() if index else ''
        following = tokens[index + 1].group() if index + 1 < len(tokens) else ''
        word = token.group().upper()
        # Keywords can also be result aliases or property owners (e.g. start).
        # EXPLAIN must still confirm that the whole statement is a read.
        identifier_context = previous.upper() in ('AS', 'WITH') or previous == ',' or following == '.'
        if word in bound_names:
            identifier_context = identifier_context or (
                previous.upper() in ('RETURN', 'DISTINCT', 'BY', 'IN')
                or previous in ('(', '[', '{', '=', '<', '>', '!')
                or following in (')', ']', ',', ';', '=', '<', '>', '!')
                or following.upper() in ('IS', 'IN')
            )
        # START can name a node variable or a literal map key.
        # A START clause (including START DATABASE) remains forbidden.
        if word == 'START':
            node_name = previous == '(' and following in (':', ')')
            map_key = previous == '{' and following == ':'
            projection = previous.upper() == 'DISTINCT' and following == ','
            comparison = previous == '>' and following.upper() == 'RETURN'
            identifier_context = identifier_context or node_name or map_key or projection or comparison
        if word in forbidden and previous not in ('.', '$', ':') and not identifier_context:
            raise ReadOnlyViolation('Write/admin clause denied')
        call_variable = (identifier_context
                         or (previous == '(' and following in (':', ')', ','))
                         or (previous == '[' and following in (':', ']', '*'))
                         or previous.upper() in ('RETURN', 'DISTINCT', 'BY'))
        if word == 'CALL' and previous not in ('.', '$', ':') and not call_variable:
            after = text[token.end():].lstrip()
            if not after.startswith('{') and not re.match(
                r'\(\s*(?:\*|[A-Za-z_][A-Za-z0-9_]*(?:\s*,\s*[A-Za-z_][A-Za-z0-9_]*)*)?\s*\)\s*\{', after):
                raise ReadOnlyViolation('Procedure calls not enabled in development guard')
    if not re.search(r'\bRETURN\b', text, re.IGNORECASE):
        raise ReadOnlyViolation('A returned read result is required')
    return query.strip().rstrip(';').strip()
