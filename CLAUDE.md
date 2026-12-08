# Civ Atlas USA（美利坚 · 开放数据六边形地图）

文明式美国六边形数据地图。管线：Python 标准库 + uv；前端：纯 ES modules + Canvas 2D，无框架无构建。

## 常用命令
- `uv run civ.py all` 全流程；`uv run civ.py serve` 本地预览；`uv run civ.py check` 契约与质量检查（FAIL 时退出码 1）
- `uv run python -m unittest discover -s tests -t .` 单元测试
- `uv run civ.py package` 打包到 dist/

## 约定
- 改 `web/data` 结构：先改 `docs/DATA_CONTRACTS.md`，再改 `pipeline/contracts.py`，再改 builder 和前端
- 缺失值一律 null，估算值必须带 est 标记；所有门槛放 builder 的 RULES，会进 meta.json 并在年鉴展示
- 取舍记在 DECISIONS.md
- 版本号在 `pipeline/builders/meta.py` 的 `VERSION` 和 `pyproject.toml`；更新记录数据在 `web/js/changelog-data.js`（页面 `#/changelog`，侧栏底部版本号进入），升版本时同步加一条

## 端口约束
- 本地预览固定 8060（`pipeline/cli.py` 的 `PORT`），已登记在 ~/.claude/ports.md；改端口先查该表
- 本机 Tailscale 访问方式见 CLAUDE.local.md（不进 git）

## 发布
- GitHub：wanghero/civ-atlas-usa（公开）。master 放源码；gh-pages 放构建好的网站（`uv run civ.py package` 后，把 `dist/civ-atlas-usa-<版本>-site.zip` 的内容加 `.nojekyll` 推到 gh-pages）
- 在线地址：https://wanghero.github.io/civ-atlas-usa/
- README.md 是英文（GitHub 默认显示），中文版是 README.zh-CN.md，两份要同步改；全部提示词公开在 PROMPTS.md，有新的提示词时按时间顺序追加（原文 + 英文翻译）
