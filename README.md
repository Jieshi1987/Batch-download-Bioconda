# 下载链接提取器

使用 Python 标准库读取网页，并将页面中所有 `<a href>` 指向的 HTTP(S) 链接写入文本文件。相对链接会转换为绝对链接，重复链接只保留一次；邮件地址、JavaScript 链接等非 HTTP(S) 地址会被忽略。

```powershell
python download_links.py "https://example.com/downloads" -o links.txt
```

省略 `-o` 时，结果默认写入当前目录下的 `download_links.txt`，每行一个链接。

运行测试：

```powershell
python -m unittest
```
