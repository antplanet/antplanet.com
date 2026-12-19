# 昆虫蚂蚁

一个独立的、非商业性的昆虫蚂蚁公益科普站点。纯静态页面，数据离线，无第三方统计与请求。

## 本地预览

在站点目录运行：

```bash
python3 -m http.server 8000
```

浏览器打开 http://localhost:8000

## 许可

- 站点文字内容：CC BY 4.0
- 数据文件：CC0 1.0
- 站点代码（HTML / CSS / JS / 构建脚本）：MIT（见 `LICENSE`）

三类许可相互独立，GitHub 仓库的 License 仅指代码部分。

## 发布

每次推送都必须纳入 `版本记录/` 目录，统一用发布脚本完成（含预检，避免遗漏）：

```bash
GH_TOKEN=xxxx python3 tools/publish.py -m "提交说明"
# 只跑预检：python3 tools/publish.py --check-only
```

发布脚本在推送前强制校验：版本记录齐备、索引与站点版本一致、对照文档存在，
且**只要站点内容有改动就必须递增 `tools/content_data.py` 的 `version` 并更新当天 `updated`**
（文案微调也不例外，不虚构未来日期）。任一不满足即中止推送并列出未升版的改动文件。

令牌仅通过环境变量传入，不写入仓库文件。

## 目录

- `*.html` —— 首页与知识页
- `assets/` —— 样式、脚本、图片
- `data/` —— 离线数据（JSON / CSV）
- `tools/` —— 构建、回测与发布脚本（含 `build.py` / `check.py` / `runtime_test.py` / `publish.py`）
- `版本记录/` —— 版本索引与逐版变更对照文档（每次推送强制纳入）
