# 参与贡献

欢迎提交 Bug、文档修正和功能改进。较大的功能请先创建 Issue，说明使用场景。

## 本地开发

推荐 Python 3.12；CI 同时验证 3.11、3.12、3.13。

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Windows 可使用 `.venv\Scripts\Activate.ps1` 激活环境；Gunicorn 仅用于 Linux 部署，Windows 开发可只安装 Flask、PyMuPDF 和 Pillow。

提交前运行：

```bash
python -m unittest discover -s tests -v
node --check static/app.js
docker compose config --quiet
```

涉及 PDF 坐标、旋转、切片或透明度时，请添加有意义的回归测试。测试文件应由程序生成，不要提交真实合同、公司印章或个人资料。

Pull Request 请说明修改目的、最终行为和验证结果。贡献按项目 AGPL-3.0-only 许可证提供。
