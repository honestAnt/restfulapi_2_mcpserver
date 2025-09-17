# 目标： 一行业务代码都不改的情况下，把业务api接口注册到mcp server上！

## mcp-context-forge + trae 集成示例

## 所需环境
1. python3.x

## 依赖：
1. [mcp-context-forge](https://github.com/IBM/mcp-context-forge)
2. 一份 OpenAPI 3.x或者swagger2.x 的接口定义json文件 (http://localhost:8080/v3/api-docs)

## 使用方法
1. 安装mcp-context-forge，这里建议参考[官方文档](https://github.com/IBM/mcp-context-forge?tab=readme-ov-file#1---minimum-viable-run),本地demo的话建议用docker跑
    。安装好，登录后大概这样：![img.png](img.png)
2. 把业务接口的swagger文件下载到本地，然后使用tool文件夹下的 [swagger2tool.py](tool/swagger2tool.py) 工具转换为mcp-tool 资源文件
3. 之后使用[json_split.py](tool/json_split.py)工具把mcp-tool资源文件分割成多个文件(注：mcp-context-forge 导入工具接口限制 单次最多200个)，每个文件对应200 工具说明
4. 进入mcp-context-forge web页面的tools页面，选择上传文件，上传转换后的文件，选择上传
![img_2.png](img_2.png)
导入工具解析日志：
![img_1.png](img_1.png)
5. 工具文件 上传解析成功后页面会自动刷新，然后工具就会出来了（这里小声吐槽下，0.6.0版本 工具太多的时候页面拉的很长，过滤目前只支持tag🐶。当然也是刚出来，希望后续能越做越好(*❦ω❦)）
![img_4.png](img_4.png)
到此业务api 注册到mcp已经完成！

## 集成客户端使用示例
### 这里仅展示结合trae 工具的效果，其他客户端使用方式请参考[mcp-context-forge](https://github.com/IBM/mcp-context-forge?tab=readme-ov-file#-using-with-claude-desktop-or-any-gui-mcp-client)
1. 进入mcp-context-forge web页面，选择🔗 Virtual Servers 页面，然后创建一个虚拟mcp服务
2. ![img_3.png](img_3.png)
注册成功，列表会出现该虚拟服务，然后点击 Export Config:
![img_5.png](img_5.png)
![img_6.png](img_6.png)
![img_7.png](img_7.png)
如何获取虚拟服务token：
![img_18.png](img_18.png)
![img_19.png](img_19.png)
![img_20.png](img_20.png)
3. 点击 右上角的“Copy to Clipboard” 按钮，然后粘贴到trae的配置文件里，更改token，然后启动trae服务，访问接口即可。
打开trae 工具，找到右上角的小⚙置按钮，点击
![img_8.png](img_8.png)
选择 mcp ，然后新建一个mcp服务
![img_10.png](img_10.png)
把刚才mcp 虚拟服务配置拷贝到这 里面来（注意把 servers改为 mcpServers,headers里面的token换掉）,点击确定，trae会自动验证该服务是否正常
![img_11.png](img_11.png)
![img_12.png](img_12.png)
4. 好了到此为止我们的mcp服务已经集成到trae中，现在让我们看下trae如何来使用！
回到trae聊天界面，然后聊天模式 选择 Builder With MCP
![img_13.png](img_13.png)
![img_14.png](img_14.png)

错误示例1：
![img_15.png](img_15.png)
错误示例2：
![img_16.png](img_16.png)
正确？：
![img_17.png](img_17.png)
小结： 可能是因为提示词的问题，现在虽然能集成，但是距离正常可用和用的好还需要再做优化（提示词工程、上下文工程）。
5. 



- [ ] 遗漏问题：
    - [ ] 1. 支持注册部分接口（正常业务中不太可能把所有接口都注册到mcp server中）。这里建议大家定义接口时候添加tag标签，然后通过tag过滤，比如给mcp的接口添加mcp tag标签
    - [ ] 2. 支持批量自动注册接口。(业务接口变更后都需要导出然后工具解析，比较繁琐，后续考虑支持自动解析，然后调用mcp-context-forge的接口 注册工具)
    - [ ] 3. 集成trae Builder Mcp提示词优化



## Disclaimer

⚠️ **Important Notice**

This project is provided for demonstration and educational purposes only. Please consider the following before using this code:

1. **No Warranty**: This software is provided "as is" without warranty of any kind, either express or implied. The entire risk as to the quality and performance of the software is with you.

2. **Use at Your Own Risk**: The authors and contributors are not responsible for any damage, loss, or security issues that may occur from using this software.

3. **Production Use**: While efforts have been made to ensure quality, this code may not be suitable for production environments without thorough testing and security review.

4. **Third-party Dependencies**: This project relies on third-party libraries and tools. Please review their respective licenses and terms of use.

5. **Modification**: Users are encouraged to review and modify the code according to their specific requirements and security standards.

6. **Support**: This project is provided without any guarantee of support or maintenance.

7. **Attribution**: When referencing or reproducing content from this project, please retain the original source address and give proper attribution to the original authors.

By using this software, you agree to these terms and acknowledge that you understand the risks involved.


