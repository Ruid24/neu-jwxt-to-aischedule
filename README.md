# neu-jwxt-to-aischedule

东北大学（NEU）本科教务系统课表 → 小爱课程表 一键导入工具。

双击运行 → 自动打开浏览器 → 登录教务系统 → 工具自动抓取课表 → 粘贴一段小爱调试数据 → 课表出现在小爱课程表 App 里。全程不需要 F12、不需要复制粘贴 JS。

- 支持 MIUI/HyperOS 系统自带的小爱课程表 与 小爱课程表独立版 App
- 自动识别实验课格式（地点/老师解析）
- 自动合并同一课程的多个教室
- 自动获取开学日期与校区作息时间（南湖/浑南）

> [!CAUTION]
> 本工具仅提供辅助作用。如果导入的课程表与教务系统显示不一致，请**时刻以教务系统为准**

## 使用环境

- Windows 10/11，装有 Edge 或 Chrome 浏览器
- **校园网，或已连接学校 OpenVPN**（纯校外 WebVPN 方式不支持）

## 使用方法（exe）

1. 在右侧 [Releases](https://github.com/Ruid24/neu-jwxt-to-aischedule/releases) 下载 `neu-jwxt-to-aischedule.exe`
2. 双击运行。工具会打开一个**独立的 Edge/Chrome 窗口**（独立配置，不影响你日常浏览器）
3. 在该窗口中登录教务系统（微信扫码或账号密码）。登录成功后工具自动继续
   - 登录状态会保留在工具目录的 `browser_profile` 文件夹中，下次运行通常无需重新登录
4. 按提示确认学期代码（默认当前学期）、课表名称、校区
5. 按程序提示粘贴小爱课程表的调试数据（获取方法见下），等待推送完成
6. 退出小爱课程表 App 重新进入，点击右上角切换课表即可看到新课表

程序同目录下会同时生成 `schedule_学期代码.csv` 备份（也可用于 WakeUP 课程表导入）。

## 小爱调试数据（UserInfo）获取方法

1. 打开小爱课程表（独立版需要先登录），点击右下角头像按钮进入课程表设置
2. 将页面滑到最下面，点击"开始新学期"下方**空白处 5 次**，进入 Debug 页面
3. 点击"点击获取 UserInfo"，在弹窗中点击复制
4. 将复制得到的调试数据粘贴到程序中

## 常见问题

**Q: 杀毒软件/Windows SmartScreen 提示风险？**
A: PyInstaller 打包的 exe 常见误报，学长不会害你的。不放心的话可以按下方"从源码运行"方式使用。

**Q: 提示"已存在同名课表"？**
A: 先在小爱课程表 App 中删除同名课表再运行。

**Q: 提示"课表数量已达上限"？**
A: 在小爱课程表 App 中删除不需要的课表后重试。

**Q: 获取到 0 门课程？**
A: 该学期课表可能尚未在教务系统发布，等学校发布后再导。

**Q: 为什么不用我日常的浏览器窗口？**
A: 新版 Chrome/Edge（136+）禁止在默认配置上开启调试端口，且正在运行的浏览器无法开启调试端口，因此工具使用独立配置窗口。登录一次后登录态会保留，之后运行无需重新登录。

**Q: 支持研究生教务系统吗？**
A: 不支持，仅支持本科教务系统（jwxt.neu.edu.cn）。

## 从源码运行

```powershell
pip install -r requirements.txt
python neu_jwxt_to_aischedule.py
```

运行测试：

```powershell
pip install pytest
pytest tests/
```

自行打包：

```powershell
pip install pyinstaller
pyinstaller --onefile --name neu-jwxt-to-aischedule neu_jwxt_to_aischedule.py
```

## 致谢

- 小爱课程表推送逻辑移植自 [CreamPig233/neu_wisedu2wakeup](https://github.com/CreamPig233/neu_wisedu2wakeup)
- 课表解析规则参考该仓库及 [PeterPtroc/neu-jwxt-to-wakeup](https://github.com/PeterPtroc/neu-jwxt-to-wakeup)

## 反馈

遇到问题请提 [Issue](https://github.com/Ruid24/neu-jwxt-to-aischedule/issues)，附上程序输出的错误信息。
