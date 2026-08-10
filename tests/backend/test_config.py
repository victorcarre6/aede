import config


def test_coerce_clamps_and_filters():
    raw = {
        "format": "mp3",
        "bitrate": "nonsense",
        "threads": 999,
        "audio_providers": ["youtube", "bogus"],
        "overwrite": "nope",
        "sponsor_block": "yes",  # not a bool → ignored
    }
    out = config._coerce_settings(raw)
    assert out["format"] == "mp3"
    assert out["bitrate"] == config.DEFAULT_SETTINGS["bitrate"]  # invalid → default
    assert out["threads"] == 16  # clamped to max
    assert out["audio_providers"] == ["youtube"]  # unknown provider dropped
    assert out["overwrite"] == "skip"  # invalid → default
    assert out["sponsor_block"] is False


def test_output_template_requires_ext():
    bad = config._coerce_settings({"output_template": "no-ext-here"})
    assert bad["output_template"] == config.DEFAULT_SETTINGS["output_template"]

    good = config._coerce_settings({"output_template": "{album}/{title}.{output-ext}"})
    assert good["output_template"] == "{album}/{title}.{output-ext}"


def test_save_and_load_roundtrip():
    saved = config.save_settings({"format": "flac", "threads": 2})
    assert saved["format"] == "flac"
    assert saved["threads"] == 2

    loaded = config.load_settings()
    assert loaded["format"] == "flac"
    assert loaded["threads"] == 2


def test_build_downloader_options_forces_flags():
    opts = config.build_downloader_options(config.DEFAULT_SETTINGS)
    assert opts["simple_tui"] is True
    assert opts["load_config"] is False
    assert opts["output"].endswith(config.DEFAULT_SETTINGS["output_template"])
    assert str(config.DOWNLOAD_DIR) in opts["output"]
