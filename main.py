# main.py
import sys
import traceback

# ====== 添加这个异常钩子 ======
def handle_exception(exc_type, exc_value, exc_traceback):
    """捕获所有未处理的异常，并打印到终端"""
    if issubclass(exc_type, KeyboardInterrupt):
        # 允许 Ctrl+C 正常退出
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return

    print("\n" + "="*60)
    print("❌ 程序发生未处理异常:")
    print("".join(traceback.format_exception(exc_type, exc_value, exc_traceback)))
    print("="*60 + "\n")

# 设置全局异常处理器
sys.excepthook = handle_exception
# ============================
from PyQt5.QtWidgets import QApplication
from ui_main_window import MyApp

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MyApp()
    window.show()
    sys.exit(app.exec_())