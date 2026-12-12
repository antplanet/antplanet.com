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

## 目录

- `*.html` —— 首页与知识页
- `assets/` —— 样式、脚本、图片
- `data/` —— 离线数据（JSON / CSV）
- `tools/` —— 构建与回测脚本
