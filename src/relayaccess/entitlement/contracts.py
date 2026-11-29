from dataclasses import dataclass

@dataclass(frozen=True)
class Rule:
    field: str
    allow: tuple[str,...]
    exclude: tuple[str,...]

    @classmethod
    def read(cls, key, record):
        raw = record[key]
        options = raw.get('allow',[])
        excepted = raw.get('deny',[])
        if not isinstance(options,list) or not isinstance(excepted,list) or not options:
            raise ValueError('服务范围必须声明允许值')
        if any(not isinstance(item,str) or not item for item in options+excepted):
            raise ValueError('服务范围含无效值')
        return cls(key, tuple(options), tuple(excepted))

    def accepts(self, value):
        return value not in self.exclude and ('*' in self.allow or value in self.allow)

SCOPE_MAP = (
    ('markets','market'),
    ('plans','subscription'),
    ('channels','channel'),
    ('audiences','audience'),
)
