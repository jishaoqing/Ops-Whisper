#!/bin/bash
# Ops-Whisper 打包脚本

echo "开始打包 Ops-Whisper..."

# 检查 PyInstaller
if ! command -v pyinstaller &> /dev/null; then
    echo "安装 PyInstaller..."
    pip3 install --break-system-packages pyinstaller
fi

# 打包
echo "执行打包..."
pyinstaller build.spec --distpath build --workpath build/tmp --clean

echo ""
echo "打包完成！"
echo "可执行文件位置: build/ops-whisper"
ls -la build/