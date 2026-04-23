# PRX (Paired Ratio eXplorer)

PRX是一个用于分析两个时间序列比值变化的工具，基于均值回归理论，帮助制定统计套利策略。

## 功能特点

- 读取包含两个标的物时间序列的CSV文件
- 计算并可视化比值变化
- 提供多种技术指标（移动均线、布林线等）
- 生成交互式HTML报告

## 安装依赖

```bash
pip install -r requirements.txt
```

## 使用方法

```bash
python prx.py input.csv output.html
```

### 可选参数

- `--date-col`：日期列名（默认第1列）
- `--col1`：标的1列名（默认第2列）
- `--col2`：标的2列名（默认第3列）
- `--date-format`：日期解析格式，默认 `%Y%m%d`
- `--window`：移动窗口长度，默认 `20`
- `--bb-k`：布林带倍数，默认 `2.0`
- `--table-rows`：报告中表格显示最近 N 行，默认 `20`

示例：
```bash
# 指定列名与日期格式
python prx.py input.csv output.html \
  --date-col date --col1 A --col2 B \
  --date-format %Y-%m-%d

# 调整窗口和布林带倍数
python prx.py input.csv output.html \
  --window 30 --bb-k 2.5

# 调整表格显示行数
python prx.py input.csv output.html \
  --table-rows 50
```

### CSV文件格式

- 第一列是日期，第二列和第三列分别是两个标的物的时间序列
- 数据用逗号分隔

示例：
```csv
date, 中证500, 中证1000
20250822,6000,6000
20250823,5900,6001
```

## 输出

生成一个HTML文件，包含：
- 交互式比值曲线图
- 数据表格
- 技术指标（移动均线、布林线等）

报告使用项目内置的 `assets/plotly.min.js`，生成后的 HTML 会引用本地 Plotly 文件，不依赖 Plotly CDN。
