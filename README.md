# 印合 · PDF 骑缝章工作台

自托管、中文界面的 PDF 骑缝章工具，基于 Flask、PyMuPDF 和 Pillow。可通过 Docker Compose / Dockge 部署，浏览器访问服务器 IP 和端口即可使用。

独立部署的网站，上传 PDF 和印章图片，按总页数将印章从左向右等宽分割，每页边缘盖一份。支持左右边缘、位置、尺寸、透明度、自动去白底、逐页预览及下载。单页文档盖完整印章。

## 功能

- PDF 按总页数等分印章，保留原文档文字与内容。
- 支持 PNG、JPG、WebP，保留透明通道，可自动去除白底。
- 可选左右边缘、10–100 mm 完整印章宽度、垂直位置及透明度。
- 支持旋转页、混合尺寸文档，逐页预览后下载。
- 不建立上传历史，不将上传文件保存至持久化目录。

## 快速开始

下载本仓库源码并解压（或使用 `git clone`），进入包含 `compose.yaml` 的目录：

```bash
docker compose up -d --build
```

打开 `http://localhost:8080`；远程服务器使用 `http://服务器IP:8080`。首次启动需要联网下载基础镜像及 Python 依赖。

## Dockge 部署

1. 找到 Dockge 配置的栈目录（通常为 `/opt/stacks`，以你的 `DOCKGE_STACKS_DIR` 和挂载配置为准）。
2. 在该目录新建 `seal-studio`，将仓库源码放入其中，确保 `compose.yaml`、`Dockerfile`、`app.py`、`templates/`、`static/` 在同一层。
3. 在 Dockge 菜单点击“扫描栈目录”，打开 `seal-studio`，执行构建并启动。
4. 默认访问 `http://服务器IP:8080`。修改主机端口可复制 `.env.example` 为 `.env`，设置 `PORT=9000` 后重新部署。

Dockge 容器与宿主机栈目录映射应遵循 [Dockge 官方部署说明](https://github.com/louislam/dockge)。本项目的构建需要完整源码，仅粘贴 Compose 文件无法完成构建。

## Ubuntu 部署（推荐 Docker）

服务器需先安装 Docker Engine 和 Docker Compose 插件。将本目录整体复制至 Ubuntu，例如 `/opt/seal-studio`，执行：

```bash
cd /opt/seal-studio
docker compose up -d --build
```

浏览器打开 `http://服务器IP:8080`。如果服务器启用了 UFW，执行 `sudo ufw allow 8080/tcp`；云服务器还需要在安全组放行 TCP 8080。

改为 9000 端口：

```bash
PORT=9000 docker compose up -d
```

查看日志、停止和更新：

```bash
docker compose logs -f --tail=100
docker compose down
docker compose up -d --build
```

## Ubuntu 不使用 Docker

```bash
sudo apt update
sudo apt install -y python3 python3-venv
cd /opt/seal-studio
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/gunicorn --bind 0.0.0.0:8080 --workers 2 --threads 2 --timeout 180 app:app
```

长期运行可使用附带的 `seal-studio.service`：部署目录固定为 `/opt/seal-studio`，建立虚拟环境并安装依赖后，将目录所有者设为 `www-data`，复制服务配置并启动：

```bash
sudo chown -R www-data:www-data /opt/seal-studio
sudo cp seal-studio.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now seal-studio
```

## 使用及处理规则

1. 上传 PDF（最大 50 MB、1–300 页）和 PNG/JPG/WebP 印章（最大 5 MB、2000 万像素）。透明 PNG 效果最佳。
2. 完整印章宽度默认 40 mm；每页切片宽度为完整宽度除以页数。原图透明边缘会自动裁掉。
3. 垂直位置 0% 为顶部、50% 为居中、100% 为底部。每页根据其可见尺寸定位；左右边缘均按文档顺序使用从左到右的切片。
4. 点击刷新预览，可输入页码查看每页；更改设置后需要刷新预览。点击生成下载最终文档。

文件不写入持久化目录，不设置上传历史，处理完毕释放内存。应用日志只记录请求信息及错误，不记录文件内容；大请求可能临时缓冲在系统临时目录，Docker 中使用内存 tmpfs。建议 2 核、2 GB 内存或以上，复杂扫描件需要更多内存。当前没有登录系统，对外开放时建议通过防火墙限制访问；传输敏感文件时配置 HTTPS 反向代理。图像盖章不是密码学数字签名，修改已签名 PDF 可能使原签名失效。

## 许可证

本项目以 **GNU Affero General Public License v3.0 only（AGPL-3.0-only）** 发布，完整条款见 [LICENSE](LICENSE)。PDF 处理依赖 PyMuPDF，其 [许可说明](https://pymupdf.readthedocs.io/en/latest/about.html#license-and-copyright)提供 AGPL 与商业许可选项。其他依赖保留各自许可证。

## 项目结构

```text
app.py                  上传校验、切片盖章与预览接口
templates/index.html    中文操作界面
static/                 页面样式与交互
tests/                  自动化验证及渲染检查脚本
Dockerfile              Linux 运行镜像
compose.yaml            Docker Compose / Dockge 配置
seal-studio.service     Ubuntu systemd 服务示例
.github/workflows/      自动测试与 Docker 构建检查
```

## 验证

安装运行依赖后执行 `python -m unittest discover -s tests -v`。覆盖等份切片、旋转/混合尺寸、预览、透明印章、无效文件与参数等场景。

开发与贡献见 [CONTRIBUTING.md](CONTRIBUTING.md)，安全边界见 [SECURITY.md](SECURITY.md)。
