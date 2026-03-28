# astrbot-plugin-model-change-marker

AstrBot 通用插件：当本次回复使用的模型，相对上一次成功回复发生变化时，在回复开头追加一个用户可见的模型首字母标记。

例如：

- 本次实际模型是 `grok-4.20-beta`
- 回复开头会被追加为 `（g）`

这个标记的设计目标是：

- 方便观察模型是否切换
- 方便观察是否发生 fallback
- 标记只给用户看，不给模型看

## 这不是命令插件

这个插件不依赖 `/search`、`/tempask` 或其它特定命令。

它会在 AstrBot 的全局 LLM 响应钩子中工作，所以普通对话、临时模型调用、以及其它依赖标准 LLM 输出链路的插件回复，都可以被它处理。

## 工作机制

插件分两步工作：

1. 在 `on_llm_response` 阶段记录这次实际模型名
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

插件优先从 LLM 的最终响应对象中读取实际模型名。

这意味着在很多 OpenAI 兼容链路中，如果真的发生了 fallback，插件有机会拿到 fallback 后的真实模型名，而不只是默认配置名。

如果当前 provider 没有暴露实际模型名，插件会退回到请求模型名或当前 provider id 进行推断。

## 配置项

见 [`_conf_schema.json`](./_conf_schema.json)。

### `mark_first_response`

- `true`：首次回复也加标记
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
├─ main.py
├─ metadata.yaml
└─ _conf_schema.json
```

## 许可证

MIT
