import io
import math
import os
import warnings

import pymupdf as fitz
from flask import Flask, jsonify, render_template, request, send_file
from PIL import Image, ImageChops, UnidentifiedImageError

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 55 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 20_000_000


def number(name, default, low, high):
    try:
        value = float(request.form.get(name, default))
    except ValueError:
        raise ValueError('参数格式不正确')
    if not math.isfinite(value) or not low <= value <= high:
        raise ValueError('参数超出允许范围')
    return value


def process(preview=False):
    pdf = request.files.get('pdf')
    seal = request.files.get('seal')
    if not pdf or not seal:
        raise ValueError('请同时上传 PDF 文件和印章图片')
    pdf_data = pdf.read(50 * 1024 * 1024 + 1)
    seal_data = seal.read(5 * 1024 * 1024 + 1)
    if len(pdf_data) > 50 * 1024 * 1024 or len(seal_data) > 5 * 1024 * 1024:
        raise ValueError('PDF 最大 50 MB，印章图片最大 5 MB')
    width = number('width', 40, 10, 100) * 72 / 25.4
    position = number('position', 50, 0, 100) / 100
    opacity = number('opacity', 100, 10, 100) / 100
    side = request.form.get('side', 'right')
    if side not in ('right', 'left'):
        raise ValueError('盖章边缘参数不正确')
    with warnings.catch_warnings():
        warnings.simplefilter('error', Image.DecompressionBombWarning)
        image = Image.open(io.BytesIO(seal_data))
        if image.format not in ('PNG', 'JPEG', 'WEBP'):
            raise ValueError('印章支持 PNG、JPG 和 WebP 图片')
        image = image.convert('RGBA')
    if request.form.get('remove_white') == 'true':
        # Preserve existing alpha; softly remove near-white paper backgrounds.
        rgb = image.convert('RGB')
        minimum = ImageChops.darker(ImageChops.darker(*rgb.split()[:2]), rgb.split()[2])
        mask = minimum.point(lambda p: min(255, max(0, (255 - p) * 6)))
        image.putalpha(ImageChops.multiply(image.getchannel('A'), mask))
    bbox = image.getbbox()
    if not bbox:
        raise ValueError('印章图片没有可见内容，请更换图片或关闭去白底')
    image = image.crop(bbox)
    image.putalpha(image.getchannel('A').point(lambda p: round(p * opacity)))
    with fitz.open(stream=pdf_data, filetype='pdf') as doc:
        if doc.is_encrypted:
            raise ValueError('PDF 已加密，请先解密后上传')
        if not 1 <= len(doc) <= 300:
            raise ValueError('支持 1–300 页的 PDF')
        # High resolution makes even narrow slices nonempty on long documents.
        target_width = max(image.width, len(doc) * 8)
        target_height = round(image.height * target_width / image.width)
        if target_width * target_height > 25_000_000:
            raise ValueError('印章图片比例过于狭长，请裁剪后上传')
        image = image.resize((target_width, target_height), Image.Resampling.LANCZOS)
        height = width * image.height / image.width
        count = len(doc)
        for index, page in enumerate(doc):
            if page.rotation:
                page.remove_rotation()
            rect = page.rect
            if height > rect.height or width / count > rect.width:
                raise ValueError('印章尺寸超过页面大小，请减小印章宽度')
            left = round(index * image.width / count)
            right = round((index + 1) * image.width / count)
            part = image.crop((left, 0, right, image.height))
            buffer = io.BytesIO()
            part.save(buffer, format='PNG')
            strip_width = width / count
            x = rect.width - strip_width if side == 'right' else 0
            y = (rect.height - height) * position
            page.insert_image(fitz.Rect(x, y, x + strip_width, y + height), stream=buffer.getvalue(), overlay=True, keep_proportion=False)
        if preview:
            page_number = number('page', 1, 1, count)
            if not page_number.is_integer():
                raise ValueError('页码必须是整数')
            selected = int(page_number) - 1
            page = doc[selected]
            pix = page.get_pixmap(matrix=fitz.Matrix(min(1.4, 1100 / page.rect.width), min(1.4, 1100 / page.rect.width)), alpha=False)
            response = send_file(io.BytesIO(pix.tobytes('png')), mimetype='image/png')
            response.headers['X-Page-Count'] = str(count)
            return response
        return send_file(io.BytesIO(doc.tobytes(garbage=4, deflate=True)), mimetype='application/pdf', as_attachment=True, download_name='骑缝章.pdf')


@app.get('/')
def index():
    return render_template('index.html')


@app.post('/api/<action>')
def handle(action):
    if action not in ('preview', 'stamp'):
        return jsonify(error='接口不存在'), 404
    try:
        return process(action == 'preview')
    except (ValueError, UnidentifiedImageError, fitz.FileDataError, fitz.EmptyFileError, Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
        message = str(error) if isinstance(error, ValueError) else '文件无法读取，请检查 PDF 或印章图片是否有效'
        return jsonify(error=message), 400
    except Exception:
        app.logger.exception('PDF processing failed')
        return jsonify(error='处理失败，请检查文件是否损坏，或尝试较小的文件'), 500


@app.errorhandler(413)
def too_large(error):
    return jsonify(error='上传内容过大：PDF 最大 50 MB，印章最大 5 MB'), 413


@app.after_request
def headers(response):
    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))
