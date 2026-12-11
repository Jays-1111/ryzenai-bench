# 部署指南 - LLM性能仪表盘

本文档介绍如何将仪表盘部署到网上，让其他人可以通过手机或电脑访问。

## 📋 部署选项对比

| 方案 | 难度 | 费用 | 优点 | 缺点 |
|------|------|------|------|------|
| **GitHub Pages** | ⭐ 简单 | 免费 | 稳定、永久、无需维护 | 需要GitHub账号 |
| **Vercel** | ⭐ 简单 | 免费 | 自动部署、速度快 | 需要绑定Git仓库 |
| **Netlify** | ⭐ 简单 | 免费 | 拖拽上传、简单 | 免费额度有限 |
| **云服务器** | ⭐⭐⭐ 复杂 | 付费 | 完全控制 | 需要技术维护 |

---

## 🚀 方案一：GitHub Pages（推荐）

### 步骤

1. **创建GitHub账号**（如果没有）
   - 访问 https://github.com
   - 注册账号

2. **创建新仓库**
   - 点击右上角 "+" → "New repository"
   - 仓库名：`llm-performance-dashboard`
   - 选择 "Public"
   - 点击 "Create repository"

3. **上传文件**
   - 在仓库页面点击 "uploading an existing file"
   - 上传以下文件：
     ```
     index.html
     app.js
     styles.css
     data.js
     ```

4. **启用 GitHub Pages**
   - 进入仓库 → Settings → Pages
   - Source 选择 "main" 分支
   - 点击 Save

5. **获取访问链接**
   - 等待几分钟后，你的网站就可以访问了
   - 链接格式：`https://你的用户名.github.io/llm-performance-dashboard/`

### 优点
- 完全免费
- 自动HTTPS
- 稳定可靠
- 支持自定义域名

---

## 🌐 方案二：Vercel（最简单）

### 步骤

1. **访问 Vercel**
   - https://vercel.com

2. **用GitHub登录**

3. **导入项目**
   - 点击 "New Project"
   - 选择你的GitHub仓库
   - 点击 "Deploy"

4. **完成！**
   - 自动获得一个 `xxx.vercel.app` 域名
   - 每次代码更新自动重新部署

---

## ☁️ 方案三：Netlify（拖拽部署）

### 步骤

1. **访问 Netlify**
   - https://app.netlify.com/drop

2. **直接拖拽**
   - 将 `llm_performance_dashboard` 文件夹拖到网页上

3. **完成！**
   - 自动获得一个随机域名
   - 可以在设置中修改域名

---

## 🔧 方案四：本地快速分享（临时）

如果只是临时让同事访问，可以使用：

### 使用 Python 服务器

```bash
# 在项目目录下运行
cd llm_performance_dashboard
python -m http.server 8080
```

然后告诉同事访问：`http://你的IP:8080`

### 使用 ngrok（公网穿透）

```bash
# 安装 ngrok
# 运行
ngrok http 8080
```

会得到一个公网URL，任何人都能访问。

---

## 📱 移动端适配

当前仪表盘已经做了响应式设计，在手机上会自动调整布局：
- 图表变为单列
- 卡片变为单列
- 表格可横向滚动

---

## 🔒 注意事项

1. **数据安全**：如果数据敏感，建议使用私有部署或添加访问控制
2. **更新数据**：每次Excel更新后，需要：
   - 重新运行 `python convert_excel_to_js_v3.py`
   - 更新部署（GitHub会自动，Netlify需要重新上传）
3. **自定义域名**：以上方案都支持绑定自己的域名

---

## 🎯 推荐方案

对于 **内部团队分享**，推荐使用 **GitHub Pages**：
1. 免费且稳定
2. 版本控制
3. 团队可以协作维护

### 快速开始命令

```bash
# 1. 初始化 Git（如果还没有）
git init

# 2. 添加文件
git add index.html app.js styles.css data.js

# 3. 提交
git commit -m "Initial commit"

# 4. 添加远程仓库（替换为你的仓库地址）
git remote add origin https://github.com/你的用户名/llm-performance-dashboard.git

# 5. 推送
git push -u origin main
```

然后在 GitHub 仓库设置中启用 Pages 即可！
