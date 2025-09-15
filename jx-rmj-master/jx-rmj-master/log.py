def logger_init():
    import logging.config
    from jsonc_parser.parser import JsoncParser
    from os import path as os_path
    import os

    # 确保日志目录存在
    log_dir = "logs"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    dirname = os_path.dirname(__file__)
    path = os_path.join(dirname, "log-config.jsonc")

    logging_config = JsoncParser.parse_file(path)
    logging.config.dictConfig(logging_config)

    logger = logging.getLogger()
    logger.info('日志配置文件地址：{}'.format(path))
    logger.info(f"日志级别 {logging._levelToName[logger.level]}")

    # 记录程序启动
    logger.info("=" * 50)
    logger.info("程序启动")
    logger.info("=" * 50)

    return logger
