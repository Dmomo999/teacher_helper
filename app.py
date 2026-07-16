import streamlit as st
from PIL import Image, ImageDraw, ImageFont, ImageOps
import io
import zipfile

# 网页配置
st.set_page_config(page_title="作业拼图加水印助手", layout="centered")
st.title("🌟 课后作业拼图加水印助手 🌟")
st.write("欢迎使用！请在下方输入名单并上传照片，系统会自动按拍照顺序拼接并打上蓝色名字水印。")

# 1. 名字配置区域
st.subheader("第一步：填写学生名单")
name_input = st.text_area(
    "请在此输入学生名单（一人一行，可以直接从微信或 Excel 复制粘贴）：",
    value="小明\n小红\n小华",
    height=150
)
student_list = [line.strip() for line in name_input.split("\n") if line.strip()]

# 2. 上传照片区域
st.subheader("第二步：上传作业照片")
uploaded_files = st.file_uploader(
    "请上传作业照片（每人需要2张，请确保你拍照的顺序和上面的名单顺序一致）：",
    type=["jpg", "png", "jpeg"],
    accept_multiple_files=True
)

# 3. 字体配置（网页版保底方案）
font_path = "font.ttf"

# 4. 开始处理
if uploaded_files:
    total_photos = len(uploaded_files)
    expected_photos = len(student_list) * 2
    
    st.info(f"📊 已上传 {total_photos} 张照片。当前名单共 {len(student_list)} 人（预计需要 {expected_photos} 张照片）。")
    
    if total_photos < 2:
        st.warning("⚠️ 请至少上传 2 张照片以进行拼接。")
    else:
        # 按照片文件的修改时间排序
        def get_photo_time(uploaded_file):
            try:
                img = Image.open(uploaded_file)
                exif = img.getexif()
                if exif and 36867 in exif: # DateTimeOriginal 的代码
                    return exif[36867]
            except:
                pass
            return uploaded_file.name # 读取不到时间就按文件名排序

        sorted_files = sorted(uploaded_files, key=get_photo_time)
        max_students = min(len(student_list), total_photos // 2)
        
        if st.button("🚀 开始一键拼接", type="primary"):
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            output_images = []
            
            for i in range(max_students):
                student_name = student_list[i]
                status_text.text(f"正在处理第 {i+1}/{max_students} 位学生 [{student_name}] 的照片...")
                
                file1 = sorted_files[i * 2]
                file2 = sorted_files[i * 2 + 1]
                
                img1 = Image.open(file1)
                img2 = Image.open(file2)
                
                img1 = ImageOps.exif_transpose(img1)
                img2 = ImageOps.exif_transpose(img2)
                
                width = img1.width
                img2_scaled = img2.resize((width, int(img2.height * (width / img2.width))))
                
                total_height = img1.height + img2_scaled.height
                combined_img = Image.new("RGB", (width, total_height))
                combined_img.paste(img1, (0, 0))
                combined_img.paste(img2_scaled, (0, img1.height))
                
                draw = ImageDraw.Draw(combined_img)
                font_size = int(width * 0.15)
                
                try:
                    font = ImageFont.truetype(font_path, font_size)
                except:
                    font = ImageFont.load_default()
                
                bbox = draw.textbbox((0, 0), student_name, font=font)
                text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
                x = (width - text_w) // 2
                y = (total_height - text_h) // 2
                
                offset = max(1, int(width * 0.005))
                for dx in [-offset, 0, offset]:
                    for dy in [-offset, 0, offset]:
                        draw.text((x + dx, y + dy), student_name, font=font, fill=(255, 255, 255))
                draw.text((x, y), student_name, font=font, fill=(30, 144, 255))
                
                img_byte_arr = io.BytesIO()
                combined_img.save(img_byte_arr, format='JPEG', quality=90)
                img_byte_arr = img_byte_arr.getvalue()
                
                output_images.append((f"{i+1:02d}_{student_name}_反馈.jpg", img_byte_arr))
                progress_bar.progress((i + 1) / max_students)
            
            status_text.text("🎉 所有照片处理完毕！")
            
            if output_images:
                zip_buffer = io.BytesIO()
                with zipfile.ZipFile(zip_buffer, "a", zipfile.ZIP_DEFLATED, False) as zip_file:
                    for filename, data in output_images:
                        zip_file.writestr(filename, data)
                
                st.subheader("第三步：下载成品")
                st.download_button(
                    label="🎁 点击一键下载全部拼图 (ZIP压缩包)",
                    data=zip_buffer.getvalue(),
                    file_name="学生作业拼图反馈.zip",
                    mime="application/zip",
                    use_container_width=True
              )
