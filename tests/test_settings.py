from config.settings import _split_command


def test_split_command_preserves_windows_executable_path() -> None:
    command = r"D:\thao\d\model\piper_windows_amd64\piper\piper.exe"
    assert _split_command(command) == [command]
