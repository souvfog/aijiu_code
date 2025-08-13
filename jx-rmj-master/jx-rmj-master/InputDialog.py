from PyQt5.QtWidgets import *


class InputDialog(QDialog):
    def __init__(self, parent=None):
        super(InputDialog, self).__init__(parent)

        self.setWindowTitle("灸法描述")
        self.resize(500, 200)  # 调整对话框的大小

        self.input_field = QTextEdit(self)
        self.input_field.setPlaceholderText("请输入录入灸法描述:")
        self.input_field.resize(480, 150)  # 调整输入框的大小

        self.ok_button = QPushButton("OK", self)
        self.ok_button.clicked.connect(self.accept)

        self.cancel_button = QPushButton("Cancel", self)
        self.cancel_button.clicked.connect(self.reject)

        self.layout = QVBoxLayout(self)
        self.layout.addWidget(self.input_field)
        self.layout.addWidget(self.ok_button)
        self.layout.addWidget(self.cancel_button)

    def get_input(self):
        return self.input_field.toPlainText()
