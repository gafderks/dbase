def mailers_from_config(config):
    """
    Converts the settings from an EMAIL_URL to the format of the MAILERS setting.
    :param dict config: result of env.email_url()
    :return: dict
    """
    backend = config["EMAIL_BACKEND"]
    options = {}
    if backend.endswith(".smtp.EmailBackend"):
        options = {
            "host": config["EMAIL_HOST"],
            "port": config["EMAIL_PORT"] or 25,
            "username": config["EMAIL_HOST_USER"] or "",
            "password": config["EMAIL_HOST_PASSWORD"] or "",
            "use_tls": config.get("EMAIL_USE_TLS", False),
            "use_ssl": config.get("EMAIL_USE_SSL", False),
            # Do not keep users waiting if the mail server does not respond
            "timeout": 10,
        }
    elif backend.endswith(".filebased.EmailBackend"):
        options = {"file_path": config["EMAIL_FILE_PATH"]}
    return {"default": {"BACKEND": backend, "OPTIONS": options}}
