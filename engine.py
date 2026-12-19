"""Static Python maintainability review. Uploaded code is parsed as text only."""
import ast
import hashlib
import io
import tokenize

from llm import complete

CONFIG = dict(name='CodeSense', title='Python review', action='Review code',
              description='Find complex branches, repeated function bodies and common Python maintenance pitfalls.',
              accept='.py', max_files=10, prompt='Python source · uploads take precedence',
              modes=['Static review','AI suggestions'], query="""def collect(records, cache=[]):
    for item in records:
        if item.active and item.amount > 0:
            try:
                cache.append(item.name)
            except:
                pass
    return cache
""")
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


class Complexity(ast.NodeVisitor):
    """Count local control flow. Nested definitions are reviewed independently."""
    def __init__(self):
        self.value = 1

    def generic_visit(self, node):
        if isinstance(node, FUNCTIONS + (ast.Lambda, ast.ClassDef)):
            return
        if isinstance(node, (ast.If, ast.IfExp, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler)):
            self.value += 1
        if isinstance(node, ast.BoolOp):
            self.value += len(node.values)-1
        if isinstance(node, ast.comprehension):
            self.value += 1+len(node.ifs)
        if isinstance(node, ast.Match):
            self.value += max(0,len(node.cases)-1)
        super().generic_visit(node)


def inspect_sources(sources):
    issues, functions, seen = [],[],{}
    for name, source in sources:
        if len(source)>150000:
            raise ValueError('Limit each module to 150,000 characters.')
        try:
            tree=ast.parse(source,filename=name)
        except SyntaxError as exc:
            raise ValueError(f'{name} line {exc.lineno}: {exc.msg}') from exc
        for node in ast.walk(tree):
            def flag(rule, message):
                issues.append([name,node.lineno,rule,message])
            if isinstance(node, ast.ExceptHandler) and node.type is None:
                flag('CS01','Catch the expected exception types explicitly.')
            if isinstance(node,ast.Compare) and any(isinstance(x, (ast.Eq,ast.NotEq)) for x in node.ops):
                if any(isinstance(x,ast.Constant) and x.value is None for x in [node.left]+node.comparators):
                    flag('CS02','Compare None with is or is not.')
            if not isinstance(node,FUNCTIONS):
                continue
            visitor=Complexity()
            for statement in node.body:
                visitor.visit(statement)
            functions.append([f'{name} · {node.name}', visitor.value])
            defaults=node.args.defaults+node.args.kw_defaults
            if any(isinstance(v,(ast.List,ast.Dict,ast.Set)) for v in defaults):
                flag('CS03','Replace mutable defaults with None and initialize inside the function.')
            if visitor.value>=8:
                flag('CS04',f'Complexity {visitor.value}. Extract a decision into a helper.')
            if node.end_lineno-node.lineno>=50:
                flag('CS05','Separate input processing, computation and output.')
            if len(node.body)>=2:
                fingerprint=hashlib.sha256(ast.dump(ast.Module(body=node.body,type_ignores=[])).encode()).digest()
                if fingerprint in seen:
                    flag('CS06','Same body as '+seen[fingerprint]+'. Consider a shared helper.')
                seen[fingerprint]=f'{name}:{node.lineno}'
    return sorted(issues),sorted(functions,key=lambda r:-r[1])


def decode(content):
    encoding,_=tokenize.detect_encoding(io.BytesIO(content).readline)
    return content.decode(encoding)


def analyze(files,query,mode):
    sources=[(name,decode(body)) for name,body in files] or [('editor.py',query)]
    if not any(s.strip() for _,s in sources):
        raise ValueError('Enter a Python module.')
    issues,functions=inspect_sources(sources)
    detail='Start with '+issues[0][2]+' at line '+str(issues[0][1]) if issues else 'No findings from the enabled rules.'
    if mode=='AI suggestions':
        detail=complete('Suggest three concrete maintainability improvements. Do not execute code.',
                        str(issues)+'\n'+'\n'.join(s for _,s in sources))
    return dict(heading='Function complexity',summary=detail,chart=functions[:25],
                metrics={'Modules':len(sources),'Functions':len(functions),'Findings':len(issues)},
                columns=['Module','Line','Rule','Suggestion'], rows=issues[:500],
                note='Highest 25 complexity scores and first 500 suggestions. Confirm each suggestion manually.')
