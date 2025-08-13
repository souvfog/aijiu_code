import pyttsx3 as pyttsx    #用于文本到语音（TTS）的库
from PyQt5.QtCore import QThread

#继承自 QThread，用于在 PyQt5 应用程序中处理多线程的语音合成任务
class LoadMedia(QThread):
    def __init__(self,text):
        super(LoadMedia,self).__init__()
        self.text = text # 语音内容
        self.engine = pyttsx.init()#初始化 pyttsx3 的语音引擎
        # 更新语言
        voices = self.engine.getProperty('voices')#获取语音引擎支持的语音列表
        for voice in voices:
            #判断是否为中文语音
            if "ZH-CN" in voice.id:
                self.engine.setProperty('voice', voice.id)  #改变语音引擎的语音

    def run(self):
        # if self.flag:
        # 调整语音引擎的属性：速率、音量...
        # rate = self.engine.getProperty('rate')
        self.engine.setProperty('rate', 150)#设置语音的速率为 150，速率越高，语速越快
        self.engine.setProperty('voice', 'com.apple.speech.synthesis.voice.sin-ji')#设置语音引擎的语音为 "sin-ji"，这是一个中文语音

        self.engine.say(self.text) # 告诉引擎需要阅读的内容
        if self.engine._inLoop: # 如果已经开始了事件循环，就不进行额外操作
            pass
        else:
            self.engine.runAndWait() # 启动引擎

