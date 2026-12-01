#!/usr/bin/env python3
"""暖纸对话 · 构建与校验脚本（只用标准库，Python 3.8+）

  python build.py 手册.md --extract                 从手册里取出 engine.html / example.json / check.py
  python build.py 手册.md data.json -o out.html     校验数据并生成页面
  python build.py 手册.md base.json ch1.json ch2.json -o out.html   长内容分章生成后合并
  可选：--source 原文.md  注入原文并检查覆盖率      --strict  有任何警告或遗漏即失败
"""
import argparse, hashlib, json, re, sys, pathlib

ICONS = {"compass", "search", "route", "car", "bulb", "factory", "sprout", "watch", "clip", "book"}
RESERVED = {"home", "settings", "sidebar", "customize", "upgrade", "downloads"}
TEXT_KEYS = set("title text label value meta note old new why source levelText time group name desc ask lead id brand user "
                "greetingSub notice storageKey thinking subtitle sub url icon art chapter filter target ok warn no tone level".split())


def block_of(md, name):
    m = re.search(r"<!-- %s:BEGIN -->\s*\n(`{3,})\w*\n(.*?)\n\1[ \t]*\n\s*<!-- %s:END -->" % (name, name), md, re.S)
    if not m:
        sys.exit("手册里找不到代码块 %s（标记注释或代码围栏被改动）" % name)
    return m.group(2) + "\n"


def digest(text):
    return hashlib.sha256(text.replace("\r\n", "\n").strip().encode("utf-8")).hexdigest()[:16]


def load_json(path):
    text = pathlib.Path(path).read_text(encoding="utf-8-sig").replace("\r\n", "\n").strip()
    if not text.startswith(("{", "[")):   # 模型常在 JSON 前后加说明和代码围栏
        fence = re.search(r"`{3,}\w*[ \t]*\n(.*?)\n[ \t]*`{3,}", text, re.S)
        if fence:
            text = fence.group(1)
    elif text.endswith("`"):
        text = text.rstrip("` \n")
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        lines = text.split("\n")
        near = "\n".join("%5d| %s" % (n + 1, lines[n][:160]) for n in range(max(0, e.lineno - 3), min(len(lines), e.lineno + 1)))
        sys.exit("%s JSON 语法错误：第 %d 行第 %d 列：%s\n%s\n常见原因：尾随逗号、注释、字符串内的英文双引号未转义、输出被截断。" % (path, e.lineno, e.colno, e.msg, near))


class Check:
    def __init__(self):
        self.errors, self.warns = [], []

    def err(self, where, msg):
        self.errors.append("%s：%s" % (where, msg))

    def warn(self, where, msg):
        self.warns.append("%s：%s" % (where, msg))

    def obj(self, v, where, required=(), optional=()):
        if not isinstance(v, dict):
            self.err(where, "应为对象 {...}")
            return False
        for k in required:
            if v.get(k) in (None, "", []):
                self.err(where, "缺少必填字段 %s" % k)
        for k, x in v.items():
            if k in TEXT_KEYS and x is not None and not (where == "根" and k == "meta"):
                if isinstance(x, bool) or not isinstance(x, (str, int, float)):
                    self.err("%s.%s" % (where, k), "应为文字")
            if k in ("key", "weak") and not isinstance(x, bool):
                self.err("%s.%s" % (where, k), "应为 true 或 false")
            if k not in required and k not in optional:
                self.err(where, "不认识的字段 %s（允许：%s）" % (k, "、".join(list(required) + list(optional))))
        return True

    def list(self, v, where, lo=1, hi=None):
        if not isinstance(v, list):
            self.err(where, "应为数组 [...]")
            return []
        if len(v) < lo:
            self.err(where, "至少需要 %d 项" % lo)
        if hi and len(v) > hi:
            self.err(where, "最多 %d 项，现有 %d 项" % (hi, len(v)))
        return v

    def text(self, v, where):
        if not isinstance(v, str) or not v.strip():
            self.err(where, "应为非空字符串")
        elif re.search(r"<\/?[a-zA-Z][^>]*>", v):
            self.warn(where, "含 HTML 标签，会按纯文字显示；只支持 **加粗**")

    def texts(self, v, where, lo=1, hi=None):
        for i, x in enumerate(self.list(v, where, lo, hi)):
            self.text(x, "%s[%d]" % (where, i))

    def fields(self, v, where):
        for i, f in enumerate(self.list(v, where, 0)):
            self.obj(f, "%s[%d]" % (where, i), ("label", "value"))

    def card(self, c, where):
        if not self.obj(c, where, (), ("title", "text", "badge", "meta", "fields", "note")):
            return
        if not (c.get("title") or c.get("text")):
            self.err(where, "title 和 text 至少填一个")
        b = c.get("badge")
        if isinstance(b, dict):
            self.obj(b, where + ".badge", ("text",), ("tone",))
            if b.get("tone") not in (None, "ok", "warn", "no", "accent"):
                self.err(where + ".badge.tone", "只能是 ok / warn / no / accent")
        if "fields" in c:
            self.fields(c["fields"], where + ".fields")

    SPEC = {  # 类型: (必填, 可选)
        "heading": (("text",), ()), "prose": (("text",), ()), "note": (("text",), ("label",)),
        "cards": (("items",), ()), "carousel": (("items",), ()), "corrections": (("items",), ()),
        "numbered": (("items",), ()), "pills": (("items",), ()), "timeline": (("events",), ()),
        "quotes": (("items",), ("levels",)), "tabs": (("tabs",), ()), "checklist": (("items",), ("title",)),
        "stages": (("items",), ()), "stats": (("items",), ()),
    }

    def block(self, b, w, nested=False):
        if not isinstance(b, dict) or not isinstance(b.get("type"), str) or b["type"] not in self.SPEC:
            got = b.get("type") if isinstance(b, dict) else b
            return self.err(w, "type 无效：%r（可选：%s）" % (got, "、".join(self.SPEC)))
        t = b["type"]
        req, opt = self.SPEC[t]
        self.obj(b, w, ("type",) + req, opt + ("id",))
        if "levels" in b:
            self.obj(b["levels"], w + ".levels", (), ("ok", "warn", "no"))
        if t in ("heading", "prose", "note"):
            return self.text(b.get("text"), w + ".text")
        if t == "numbered":
            return self.texts(b.get("items"), w + ".items", 1, 9)
        if t == "pills":
            return self.texts(b.get("items"), w + ".items", 2, 4)
        if t == "checklist":
            return self.texts(b.get("items"), w + ".items")
        if t == "tabs":
            if nested:
                return self.err(w, "tabs 里不能再嵌套 tabs")
            for i, tab in enumerate(self.list(b.get("tabs"), w + ".tabs", 2, 3)):
                p = "%s.tabs[%d]" % (w, i)
                if self.obj(tab, p, ("label", "blocks")):
                    if len(str(tab.get("label", ""))) > 12:
                        self.warn(p + ".label", "超过 12 字，手机上会挤")
                    for j, sub in enumerate(self.list(tab.get("blocks"), p + ".blocks")):
                        self.block(sub, "%s.blocks[%d]" % (p, j), True)
            return
        key = "events" if t == "timeline" else "items"
        items = self.list(b.get(key), "%s.%s" % (w, key), 1, 8 if t == "carousel" else None)
        for i, x in enumerate(items):
            p = "%s.%s[%d]" % (w, key, i)
            if t in ("cards", "carousel"):
                self.card(x, p)
            elif t == "corrections":
                self.obj(x, p, ("old", "new"), ("why",))
            elif t == "timeline":
                if self.obj(x, p, ("time",), ("text", "group", "key", "note", "fields")):
                    if not (x.get("text") or x.get("fields")):
                        self.err(p, "text 和 fields 至少填一个")
                    if "fields" in x:
                        self.fields(x["fields"], p + ".fields")
            elif t == "quotes":
                if self.obj(x, p, ("text", "level"), ("source", "levelText")):
                    if x.get("level") not in ("ok", "warn", "no"):
                        self.err(p + ".level", "只能是 ok / warn / no")
                    if not x.get("source"):
                        self.warn(p, "引语没有 source")
            elif t == "stages":
                if self.obj(x, p, ("title", "tasks"), ("badge", "text")):
                    self.texts(x.get("tasks"), p + ".tasks")
            elif t == "stats":
                if self.obj(x, p, ("value", "label"), ("source", "weak", "note")):
                    if not x.get("source"):
                        self.warn(p, "数字没有 source")
        if t == "timeline" and items:
            keys = sum(1 for e in items if isinstance(e, dict) and e.get("key"))
            if keys > max(5, len(items) // 5):
                self.warn(w, "重点节点 %d 个，过多会失去重点（建议约 15%%）" % keys)
            if len({str(e.get("group")) for e in items if isinstance(e, dict) and e.get("group")}) > 5:
                self.warn(w, "分组超过 5 个，筛选条过长")

    def run(self, d):
        if not self.obj(d, "根", ("meta", "chapters"), ("hero", "quick", "sources", "raw")):
            return
        m = d.get("meta")
        if self.obj(m, "meta", ("title",), ("brand", "user", "greetingSub", "notice", "storageKey", "art", "thinking", "suggest")):
            if m.get("art") not in (None, "road", "book"):
                self.err("meta.art", "只能是 road 或 book")
            if "suggest" in m:
                self.texts(m["suggest"], "meta.suggest", 0)
        h = d.get("hero")
        if h is not None and self.obj(h, "hero", ("title", "subtitle"), ("stops",)):
            for i, s in enumerate(self.list(h.get("stops", []), "hero.stops", 0, 6)):
                if self.obj(s, "hero.stops[%d]" % i, ("label", "sub")) and len(str(s.get("label", ""))) > 7:
                    self.warn("hero.stops[%d].label" % i, "超过 7 字会被省略")
        ids, targets = [], {}
        for i, c in enumerate(self.list(d.get("chapters"), "chapters", 1, 12)):
            w = "chapters[%d]" % i
            if not self.obj(c, w, ("id", "name", "desc", "ask", "lead", "icon", "blocks")):
                continue
            cid = str(c.get("id", ""))
            if not re.match(r"^[a-z][a-z0-9-]*$", cid) or cid in RESERVED or cid.startswith("comment-"):
                self.err(w + ".id", "须为小写字母开头的英文/数字/连字符，且不能用保留词：%r" % cid)
            if cid in ids:
                self.err(w + ".id", "重复：%s" % cid)
            ids.append(cid)
            if str(c.get("icon")) not in ICONS:
                self.err(w + ".icon", "可选：%s" % "、".join(sorted(ICONS)))
            for k, n in (("name", 8), ("desc", 18), ("lead", 80), ("ask", 28)):
                if len(str(c.get(k, ""))) > n:
                    self.warn("%s.%s" % (w, k), "建议不超过 %d 字" % n)
            blocks = self.list(c.get("blocks"), w + ".blocks")
            targets[cid] = [b.get("id") for b in blocks if isinstance(b, dict)]
            for j, b in enumerate(blocks):
                self.block(b, "%s.blocks[%d]" % (w, j))
        for i, q in enumerate(self.list(d.get("quick", []), "quick", 0, 6)):
            w = "quick[%d]" % i
            if self.obj(q, w, ("label", "chapter"), ("ask", "lead", "tab", "filter", "target")):
                if q.get("chapter") not in ids:
                    self.err(w + ".chapter", "没有这个章节：%r" % q.get("chapter"))
                elif q.get("target") and q["target"] not in targets[q["chapter"]]:
                    self.err(w + ".target", "章节里没有 id 为 %r 的区块" % q["target"])
                if "tab" in q and (type(q["tab"]) is not int or q["tab"] < 0):
                    self.err(w + ".tab", "应为从 0 开始的整数")
                if len(str(q.get("label", ""))) > 14:
                    self.warn(w + ".label", "建议不超过 14 字")
        for i, s in enumerate(self.list(d.get("sources", []), "sources", 0)):
            if self.obj(s, "sources[%d]" % i, ("url",), ("title",)) and not re.match(r"^https?://", str(s.get("url", ""))):
                self.err("sources[%d].url" % i, "只支持 http(s) 链接")


def norm(s):
    return re.sub(r"[\W_]+", "", s).lower()


def strings(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for k, x in v.items():
            if k != "raw":
                yield from strings(x)
    elif isinstance(v, list):
        for x in v:
            yield from strings(x)


def coverage(source, data):
    """原文的每个表格单元格、列表项、段落是否都出现在数据里（忽略标点与空白）。"""
    hay = "\u0001".join(norm(x) for x in strings(data))
    units, lines, fenced = [], source.split("\n"), False
    for n, line in enumerate(lines):
        line = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", line.strip())   # 链接只比对文字
        if line.startswith("```"):
            fenced = not fenced
            continue
        if fenced or not line or line.startswith("#") or re.match(r"^[-*_]{3,}$", line):
            continue
        if line.startswith("|"):
            nxt = lines[n + 1].strip() if n + 1 < len(lines) else ""
            if re.match(r"^\|[\s:|-]+\|$", line) or re.match(r"^\|[\s:|-]+\|$", nxt):
                continue
            parts = line.strip("|").split("|")
        else:
            parts = [re.sub(r"^([-*]|\d+\.|>)\s+", "", line)]
        for p in parts:
            units += [x for x in re.split(r"\*\*|[：:；;。]", p) if len(norm(x)) >= 4]
    missing = [u.strip() for u in units if norm(u) not in hay]
    return len(units), missing


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("guide")
    ap.add_argument("data", nargs="*")
    ap.add_argument("-o", "--out", default="out.html")
    ap.add_argument("--source")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--extract", action="store_true")
    a = ap.parse_args()
    guide = pathlib.Path(a.guide).read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    engine = block_of(guide, "ENGINE")
    if a.extract:
        for name, fn in (("ENGINE", "engine.html"), ("EXAMPLE", "example.json"), ("CHECK", "check.py")):
            pathlib.Path(fn).write_text(block_of(guide, name), encoding="utf-8")
            print("已取出", fn)
    if not a.data:
        return
    data = load_json(a.data[0])
    for extra in a.data[1:]:   # 后续文件是单个章节对象或章节数组
        more = load_json(extra)
        if not isinstance(data, dict) or not isinstance(data.setdefault("chapters", []), list):
            sys.exit("第一个数据文件必须是完整的根对象（含 meta，chapters 可为 []）")
        data["chapters"].extend(more if isinstance(more, list) else [more])
    c = Check()
    m = re.search(r"引擎指纹：`([0-9a-f]{16})`", guide)
    if not m or m.group(1) != digest(engine):
        c.warn("引擎", "代码与手册记录的指纹不一致（被改动过）。请换回原版手册，或确认改动后更新指纹为 %s" % digest(engine))
    if engine.count("__DATA__") != 1:
        sys.exit("引擎代码损坏：占位符 __DATA__ 应恰好出现一次")
    c.run(data)
    if a.source:
        source = pathlib.Path(a.source).read_text(encoding="utf-8-sig").replace("\r\n", "\n")
        if not c.errors:
            total, missing = coverage(source, data)
            print("原文覆盖：%d / %d 个片段" % (total - len(missing), total))
            for u in missing[:25]:
                c.warn("遗漏", u[:70])
            if len(missing) > 25:
                c.warn("遗漏", "另有 %d 处" % (len(missing) - 25))
        if isinstance(data, dict):
            data["raw"] = source
    for w in c.warns:
        print("警告 ·", w)
    for e in c.errors:
        print("错误 ·", e)
    if c.errors or (a.strict and c.warns):
        sys.exit("\n未生成页面：%d 个错误，%d 个警告。把以上信息原样发给模型修正 data.json。" % (len(c.errors), len(c.warns)))
    blob = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    pathlib.Path(a.out).write_text(engine.replace("__DATA__", blob), encoding="utf-8")
    print("已生成 %s（%d 个章节，%d 个警告）" % (a.out, len(data["chapters"]), len(c.warns)))


if __name__ == "__main__":
    main()
