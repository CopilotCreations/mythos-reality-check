"""Tests for MythOSShell."""

import pytest
from src.shell import MythOSShell
from src.kernel import Kernel


class TestMythOSShell:
    """Test cases for MythOSShell class."""
    
    def test_shell_creation(self):
        """Test shell creation with defaults.

        Verifies that a new shell has the expected default prompt,
        is not running, and has a kernel instance.
        """
        shell = MythOSShell()
        
        assert shell.prompt == "mythos> "
        assert shell.running == False
        assert shell.kernel is not None
    
    def test_shell_creation_with_kernel(self, reliable_kernel):
        """Test shell creation with custom kernel.

        Args:
            reliable_kernel: A pytest fixture providing a reliable kernel instance.
        """
        shell = MythOSShell(kernel=reliable_kernel)
        
        assert shell.kernel == reliable_kernel
    
    def test_parse_input_simple(self):
        """Test parsing simple input.

        Verifies that a single command without arguments is parsed correctly.
        """
        shell = MythOSShell()
        
        command, args = shell.parse_input("status")
        
        assert command == "status"
        assert args == []
    
    def test_parse_input_with_args(self):
        """Test parsing input with arguments.

        Verifies that a command with arguments is split correctly into
        command and argument list.
        """
        shell = MythOSShell()
        
        command, args = shell.parse_input("spawn my_task 5")
        
        assert command == "spawn"
        assert args == ["my_task", "5"]
    
    def test_parse_input_empty(self):
        """Test parsing empty input.

        Verifies that an empty string returns an empty command and args.
        """
        shell = MythOSShell()
        
        command, args = shell.parse_input("")
        
        assert command == ""
        assert args == []
    
    def test_parse_input_whitespace(self):
        """Test parsing whitespace input.

        Verifies that whitespace-only input is treated as empty input.
        """
        shell = MythOSShell()
        
        command, args = shell.parse_input("   ")
        
        assert command == ""
        assert args == []
    
    def test_parse_input_case_insensitive(self):
        """Test command parsing is case insensitive.

        Verifies that uppercase commands are converted to lowercase.
        """
        shell = MythOSShell()
        
        command, args = shell.parse_input("STATUS")
        
        assert command == "status"
    
    def test_execute_help(self, shell):
        """Test executing help command.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        output = shell.execute_command("help", [])
        
        assert "Available commands" in output
    
    def test_execute_help_specific(self, shell):
        """Test executing help for specific command.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        output = shell.execute_command("help", ["status"])
        
        assert "status" in output.lower()
    
    def test_execute_about(self, shell):
        """Test executing about command.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        output = shell.execute_command("about", [])
        
        assert "MythOS" in output
    
    def test_execute_status(self, shell):
        """Test executing status command.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        output = shell.execute_command("status", [])
        
        assert "System Status" in output
        assert "Uptime" in output
    
    def test_execute_ps(self, shell):
        """Test executing ps command.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        shell.run_command("spawn test_task")
        output = shell.execute_command("ps", [])
        
        assert "PID" in output
    
    def test_execute_ps_empty(self, shell):
        """Test executing ps with no processes.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        output = shell.execute_command("ps", [])
        
        assert "No processes" in output or "PID" in output
    
    def test_execute_spawn(self, shell):
        """Test executing spawn command.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        output = shell.execute_command("spawn", ["my_task"])
        
        assert "Spawned" in output
        assert "my_task" in output
    
    def test_execute_spawn_with_priority(self, shell):
        """Test executing spawn with priority.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        output = shell.execute_command("spawn", ["priority_task", "8"])
        
        assert "Spawned" in output
    
    def test_execute_spawn_no_args(self, shell):
        """Test spawn without arguments.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        output = shell.execute_command("spawn", [])
        
        assert "Usage" in output
    
    def test_execute_run(self, shell):
        """Test executing run command.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        output = shell.execute_command("run", ["2", "+", "2"])
        
        assert "Result" in output or "fault" in output.lower()
    
    def test_execute_mem_status(self, shell):
        """Test mem command without args shows status.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        output = shell.execute_command("mem", [])
        
        assert "Memory Status" in output
    
    def test_execute_mem_read(self, shell):
        """Test mem read command.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        shell.execute_command("mem", ["write", "100", "42"])
        output = shell.execute_command("mem", ["read", "100"])
        
        assert "[100]" in output
    
    def test_execute_mem_write(self, shell):
        """Test mem write command.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        output = shell.execute_command("mem", ["write", "100", "hello"])
        
        assert "Written" in output
    
    def test_execute_mem_alloc(self, shell):
        """Test mem alloc command.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        output = shell.execute_command("mem", ["alloc", "10"])
        
        assert "Allocated" in output
    
    def test_execute_mem_free(self, shell):
        """Test mem free command.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        shell.execute_command("mem", ["write", "100", "data"])
        output = shell.execute_command("mem", ["free", "100"])
        
        assert "Freed" in output
    
    def test_execute_sleep(self, shell):
        """Test sleep command.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        output = shell.execute_command("sleep", ["0.01"])
        
        assert "Requested" in output
        assert "Actual" in output
    
    def test_execute_time(self, shell):
        """Test time command.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        output = shell.execute_command("time", [])
        
        assert "System time" in output
    
    def test_execute_logs(self, shell):
        """Test logs command.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        shell.run_command("spawn log_test")
        output = shell.execute_command("logs", [])
        
        assert "No logs" in output or "[" in output
    
    def test_execute_reality(self, shell):
        """Test reality command.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        output = shell.execute_command("reality", [])
        
        assert "REALITY" in output or "reality" in output.lower()
    
    def test_execute_kill(self, shell):
        """Test kill command.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        shell.run_command("spawn to_kill")
        processes = shell.syscalls.list_processes().value
        if processes:
            pid = processes[0]["pid"]
            output = shell.execute_command("kill", [pid])
            assert "terminated" in output.lower() or "error" in output.lower()
    
    def test_execute_clear(self, shell):
        """Test clear command.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        output = shell.execute_command("clear", [])
        
        assert "\033[2J" in output  # ANSI clear sequence
    
    def test_execute_exit(self, shell):
        """Test exit command.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        output = shell.execute_command("exit", [])
        
        assert shell.running == False
        assert "Goodbye" in output
    
    def test_execute_unknown_command(self, shell):
        """Test executing unknown command.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        output = shell.execute_command("unknown_cmd", [])
        
        assert "Unknown command" in output
    
    def test_run_command(self, shell):
        """Test run_command method.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        output = shell.run_command("status")
        
        assert "System Status" in output
    
    def test_run_script(self, shell):
        """Test running a script.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        script = """
        # Comment line
        spawn task1
        spawn task2
        ps
        """
        
        outputs = shell.run_script(script)
        
        assert len(outputs) == 3
    
    def test_get_history(self, shell):
        """Test command history.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        # run_command doesn't add to history, need to add manually
        shell._history.append("status")
        shell._history.append("ps")
        
        history = shell.get_history()
        
        assert "status" in history
        assert "ps" in history
    
    def test_alias_commands(self, shell):
        """Test command aliases work.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        output1 = shell.execute_command("stat", [])
        output2 = shell.execute_command("health", [])
        
        assert "System Status" in output1 or "Uptime" in output1


class TestCommandRegistry:
    """Test cases for CommandRegistry."""
    
    def test_register_command(self, shell):
        """Test registering a custom command.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        def custom_cmd(args):
            return f"Custom: {args}"
        
        shell.commands.register(
            "custom",
            custom_cmd,
            "A custom command",
            "custom <args>"
        )
        
        output = shell.execute_command("custom", ["arg1", "arg2"])
        assert "Custom" in output
    
    def test_register_with_aliases(self, shell):
        """Test registering command with aliases.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        def test_cmd(args):
            return "Test output"
        
        shell.commands.register(
            "testcmd",
            test_cmd,
            "Test command",
            "testcmd",
            aliases=["tc", "t"]
        )
        
        output1 = shell.execute_command("testcmd", [])
        output2 = shell.execute_command("tc", [])
        output3 = shell.execute_command("t", [])
        
        assert output1 == output2 == output3
    
    def test_list_commands(self, shell):
        """Test listing all commands.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        commands = shell.commands.list_commands()
        
        assert len(commands) > 0
        assert any(c.name == "status" for c in commands)
    
    def test_get_help(self, shell):
        """Test getting help text.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        help_text = shell.commands.get_help()
        
        assert "Available commands" in help_text
    
    def test_get_help_specific(self, shell):
        """Test getting help for specific command.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        help_text = shell.commands.get_help("status")
        
        assert "status" in help_text
    
    def test_get_help_unknown(self, shell):
        """Test getting help for unknown command.

        Args:
            shell: A pytest fixture providing a shell instance.
        """
        help_text = shell.commands.get_help("unknown")
        
        assert "Unknown command" in help_text
