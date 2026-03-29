# astrbot-plugin-model-change-marker

AstrBot 通用插件：当本次回复使用的模型，相对上一次成功回复发生变化时，在回复开头追加一个用户可见的模型首字母标记。

例如：

- 上一次模型是 `gpt-4.1-mini`
- 这一次模型切换成 `claude-sonnet-4`
- 那么这一条回复开头会被加上 `（c）`

这个标记的目的主要是：

- 观察模型是否发生切换
- 观察是否发生 fallback
- 让用户快速识别本次实际使用的模型链路

## 这不是命令插件

这个插件不依赖 `/search`、`/tempask` 或其他特定命令。

它工作在 AstrBot 的全局 LLM 响应链路上，所以普通对话、临时切模、以及其他依赖标准 LLM 输出链路的插件回复，都可能被它处理。

## 工作机制

插件分两步工作：

1. 在 `on_llm_response` 阶段记录这次实际使用的模型名
2. 在 `on_decorating_result` 阶段给最终发出去的消息前面加标记

因此：

- 标记不会进入模型上下文
- 模型自己看不到这个标记
- 这只是发消息前的显示层修饰

## 变化判定规则

- 如果本次模型和上一次成功回复使用的模型不同，就加标记
- 如果相同，就不加标记

默认情况下，首次成功回复也会加一次标记，用来建立观察基线。

## 模型名来源

插件优先从最终响应对象里读取实际模型名。

如果当前 provider 没有暴露真实模型名，插件会退回到请求模型名或当前 provider id 进行推断。

## 配置项

见 [`_conf_schema.json`](./_conf_schema.json)。

### `mark_first_response`

- `true`：首次成功回复也加标记
- `false`：只有和上一次不同才加标记

## 安装

把插件目录放到 AstrBot 插件目录下，例如：

```text
AstrBot/data/plugins/astrbot_plugin_model_change_marker
```

然后重启 AstrBot。

## 文件结构

```text
astrbot_plugin_model_change_marker/
├── main.py
├── metadata.yaml
└── _conf_schema.json
```

## 许可

MIT
