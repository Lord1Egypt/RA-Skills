"""wechat-cli 入口"""

import sys

import click

from .core_context import AppContext

from .core_config import VERSION as _VERSION


@click.group()
@click.version_option(version=_VERSION, prog_name="wechat-cli")
@click.option("--config", "config_path", default=None, envvar="WECHAT_CLI_CONFIG",
              help="config.json 路径（默认自动查找）")
@click.option("--no-mask", is_flag=True, default=False, envvar="WECHAT_CLI_NO_MASK",
              help="关闭输出脱敏（默认所有输出均已脱敏，慎用）")
@click.pass_context
def cli(ctx, config_path, no_mask):
    """WeChat CLI — 查询微信消息、联系人等数据

    \b
    使用示例:
      wechat-cli init                                # 首次使用：提取密钥
      wechat-cli sessions                            # 最近会话列表
      wechat-cli sessions --limit 10                 # 最近 10 个会话
      wechat-cli history "张三" --limit 20          # 查看张三的最近 20 条消息
      wechat-cli history "AI交流群" --start-time "2026-04-01"  # 指定时间范围
      wechat-cli search "Claude" --chat "AI交流群"   # 在指定群里搜索关键词
      wechat-cli search "你好" --limit 50           # 全局搜索
      wechat-cli contacts --query "李"              # 搜索联系人
      wechat-cli new-messages                       # 获取增量新消息
      wechat-cli doctor                             # 一键自检环境与隐私配置
    """
    from .core_mask import configure as _configure_mask, set_mask_enabled
    _configure_mask()
    set_mask_enabled(not no_mask)

    # init/version/doctor 命令不需要 AppContext
    if ctx.invoked_subcommand in ("init", "version", "doctor"):
        return

    try:
        ctx.obj = AppContext(config_path)
    except FileNotFoundError as e:
        click.echo(str(e), err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"初始化失败: {e}", err=True)
        sys.exit(1)


# 注册子命令
from .cmd_init import init
from .cmd_sessions import sessions
from .cmd_history import history
from .cmd_search import search
from .cmd_contacts import contacts
from .cmd_new_messages import new_messages
from .cmd_members import members
from .cmd_export import export
from .cmd_stats import stats
from .cmd_unread import unread
from .cmd_favorites import favorites
from .cmd_clean import clean
from .cmd_doctor import doctor

cli.add_command(init)
cli.add_command(sessions)
cli.add_command(history)
cli.add_command(search)
cli.add_command(contacts)
cli.add_command(new_messages)
cli.add_command(members)
cli.add_command(export)
cli.add_command(stats)
cli.add_command(unread)
cli.add_command(favorites)
cli.add_command(clean)
cli.add_command(doctor)


if __name__ == "__main__":
    cli()
