from docutils.nodes import SkipNode
from latex2mathml.converter import convert

project = "Fornaxxshriker"
release = "0.1.0"
language = "zh_CN"
html_search_language = "zh"
html_theme = "shibuya"
html_theme_options = {
    "accent_color": "jade",
    "github_url": "https://github.com/pty819/Fornaxxshriker",
    "show_ai_links": False,
}
html_math_renderer = "native_mathml"
exclude_patterns = ["_build", ".DS_Store"]
html_static_path = ["_static"]


def visit_inline_math(translator, node):
    translator.body.append(convert(node.astext(), display="inline"))
    raise SkipNode


def visit_block_math(translator, node):
    translator.body.append(translator.starttag(node, "div", CLASS="math"))
    translator.body.append(convert(node.astext(), display="block"))
    translator.body.append("</div>\n")
    raise SkipNode


def setup(app):
    app.add_js_file("zh-stemmer.js", priority=300)
    app.add_js_file("diagram-viewer.js", defer="defer")
    app.add_css_file("diagram-viewer.css")
    app.add_html_math_renderer(
        "native_mathml", (visit_inline_math, None), (visit_block_math, None)
    )
