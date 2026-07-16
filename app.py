import streamlit as st
from PIL import Image, ImageDraw, ImageFont, ImageOps
import io
import zipfile
import os
import urllib.request

# 网页配置
st.set_page_config(page_title="教师作业拼图加水印助手", layout="centered")
st.title("🌟 教师作业拼图加水印助手 (专业版) 🌟")
st.write("欢迎使用！本版本支持【自定义水印颜色】与【手机直接长按保存图片】。")

# --- 核心组件：自动下载免费中文字体 ---
font_path = "ZCOOLKuaiLe-Regular.ttf"
if not os.path.exists(font_path):
    with st.spinner("正在为您初始化中文字体组件，请稍候..."):
        try:
            url = "https://github.com/google/fonts/raw/main/ofl/zcoolkuaile/ZCOOLKuaiLe-Regular.ttf"
            urllib.request.urlretrieve(url, font_path)
        except Exception as e:
            st.warning(f"⚠️ 自动字体下载失败，水印可能会无法显示。错误原因: {e}")

# 1. 配置区域
st.subheader("第一步：基础配置")
col1, col2 = st.columns([2, 1])

with col1:
    name_input = st.text_area(
        "📝 请在此输入学生名单（一人一行）：",
        value="小明\n小红\n小华",
        height=150
    )
    student_list = [line.strip() for line in name_input.split("\n") if line.strip()]

with col2:
    # 新增：水印颜色选择器
    color_option = st.selectbox(
        "🎨 选择水印颜色",
        options=["天蓝色", "鲜红色", "护眼绿", "明黄色", "纯白色", "黑色"],
        index=0
    )
    
    # 颜色映射表 (RGB)
    color_map = {
        "天蓝色": (30, 144, 255),
        "鲜红色": (255, 69, 0),
        "护眼绿": (46, 139, 87),
        "明黄色": (255, 215, 0),
        "纯白色": (255, 255, 255),
        "黑色": (0, 0, 0)
    }
    selected_color = color_map[color_option]

# 2. 上传照片区域
st.subheader("第二步：上传作业照片")
uploaded_files = st.file_uploader(
    "📸 请上传作业照片（每人2张，请确保拍照顺序与名单一致）：",
    type=["jpg", "png", "jpeg"],
    accept_multiple_files=True
)

# 3. 开始处理
if uploaded_files:
    total_photos = len(uploaded_files)
    st.info(f"📊 已上传 {total_photos} 张照片。当前名单共 {len(student_list)} 人。")
    
    if total_photos < 2:
        st.warning("⚠️ 请至少上传 2 张照片以进行拼接。")
    else:
        # 排序：优先按拍摄时间，没有就按文件名
        def get_photo_time(uploaded_file):
            try:
                img = Image.open(uploaded_file)
                exif = img.getexif()
                if exif and 36867 in exif:
                    return exif[36867]
            except:
                pass
            return uploaded_file.name

        sorted_files = sorted(uploaded_files, key=get_photo_time)
        max_students = min(len(student_list), total_photos // 2)
        
        if st.button("🚀 开始一键拼接", type="primary"):
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            output_images = []
            
            # 临时存储生成好用于展示的图片列表
            preview_list = []
            
            for i in range(max_students):
                student_name = student_list[i]
                status_text.text(f"正在处理第 {i+1}/{max_students} 位学生 [{student_name}] 的照片...")
                
                # 读取两张照片
                file1 = sorted_files[i * 2]
                file2 = sorted_files[i * 2 + 1]
                
                img1 = Image.open(file1)
                img2 = Image.open(file2)
                
                # 修复手机拍照旋转方向问题
                img1 = ImageOps.exif_transpose(img1)
                img2 = ImageOps.exif_transpose(img2)
                
                # 【防崩溃优化】限制最大宽度 1200 像素
                MAX_WIDTH = 1200
                if img1.width > MAX_WIDTH:
                    h1 = int(img1.height * (MAX_WIDTH / img1.width))
                    img1 = img1.resize((MAX_WIDTH, h1), Image.Resampling.LANCZOS)
                
                # 让第二张图与第一张图宽度对齐
                target_width = img1.width
                img2_scaled = img2.resize((target_width, int(img2.height * (target_width / img2.width))), Image.Resampling.LANCZOS)
                
                # 拼接图片
                total_height = img1.height + img2_scaled.height
                combined_img = Image.new("RGB", (target_width, total_height))
                combined_img.paste(img1, (0, 0))
                combined_img.paste(img2_scaled, (0, img1.height))
                
                # 释放单张图片内存
                img1.close()
                img2.close()
                img2_scaled.close()
                
                # 绘制水印
                draw = ImageDraw.Draw(combined_img)
                font_size = int(target_width * 0.12)
                
                # 尝试加载下载的中文字体
                try:
                    font = ImageFont.truetype(font_path, font_size)
                except:
                    font = ImageFont.load_default()
                
                bbox = draw.textbbox((0, 0), student_name, font=font)
                text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
                x = (target_width - text_w) // 2
                y = (total_height - text_h) // 2
                
                # 绘制文字描边（如果选了白色或黑色水印，描边颜色做对比调整）
                stroke_color = (255, 255, 255) if selected_color != (255, 255, 255) else (0, 0, 0)
                offset = max(1, int(target_width * 0.005))
                for dx in [-offset, 0, offset]:
                    for dy in [-offset, 0, offset]:
                        draw.text((x + dx, y + dy), student_name, font=font, fill=stroke_color)
                
                # 绘制所选颜色的主文字
                draw.text((x, y), student_name, font=font, fill=selected_color)
                
                # 转为字节流
                img_byte_arr = io.BytesIO()
                combined_img.save(img_byte_arr, format='JPEG', quality=85)
                img_data = img_byte_arr.getvalue()
                
                filename = f"{i+1:02d}_{student_name}_反馈.jpg"
                output_images.append((filename, img_data))
                
                # 存入用于网页预览和单张下载的列表
                preview_list.append((student_name, filename, img_data))
                
                combined_img.close()
                progress_bar.progress((i + 1) / max_students)
            
            status_text.text("🎉 所有照片处理完毕！")
            
            # 保存到 session_state 避免刷新丢失
            st.session_state["preview_list"] = preview_list
            st.session_state["output_images"] = output_images

# 4. 显示和下载结果
if "preview_list" in st.session_state and st.session_state["preview_list"]:
    st.subheader("第三步：查看与下载拼图成品")
    st.success("💡 手机用户提示：可以在下方长按拼图照片，直接【保存到手机相册】。")
    
    # 遍历显示每张图和单张下载按钮
    for student_name, filename, img_data in st.session_state["preview_list"]:
        # 显示学生名字作为标题
        st.write(f"📌 **{student_name} 的作业反馈图：**")
        
        # 直接在页面上渲染出图片
        st.image(img_data, use_container_width=True)
        
        # 单张下载按钮
        st.download_button(
            label=f"📥 单独下载 {student_name} 的图片",
            data=img_data,
            file_name=filename,
            mime="image/jpeg",
            key=filename  # 保证唯一性
        )
        st.write("---")  # 分割线
    
    # 打包整体 ZIP 按钮，供需要打包的老师使用
    if "output_images" in st.session_state and st.session_state["output_images"]:
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "a", zipfile.ZIP_DEFLATED, False) as zip_file:
            for filename, data in st.session_state["output_images"]:
                zip_file.writestr(filename, data)
        
        st.subheader("📦 备用通道：一键打包下载")
        st.download_button(
            label="🎁 点击下载全部拼图压缩包 (ZIP)",
            data=zip_buffer.getvalue(),
            file_name="学生作业拼图反馈.zip",
            mime="application/zip",
            use_container_width=True
    )
