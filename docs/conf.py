project = "Fornaxxshriker"
release = "0.1.0"
language = "zh_CN"
html_search_language = "zh"
html_theme = "furo"
exclude_patterns = ["_build", ".DS_Store"]
html_static_path = ["_static"]


def setup(app):
    app.add_js_file("zh-stemmer.js", priority=300)
