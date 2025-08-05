#!/usr/bin/env python3
"""
Test script to verify Ctrl+C handling in the video panel application.
"""
import subprocess
import signal
import time
import sys

def test_ctrl_c():
    print("Testing Ctrl+C handling...")
    
    # Start the application
    proc = subprocess.Popen(
        ["poetry", "run", "start"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    
    print(f"Started application with PID: {proc.pid}")
    
    # Give the app time to start
    time.sleep(2)
    
    # Send SIGINT (Ctrl+C equivalent)
    print("Sending SIGINT (Ctrl+C) signal...")
    proc.send_signal(signal.SIGINT)
    
    # Wait for the process to terminate
    try:
        stdout, stderr = proc.communicate(timeout=5)
        print(f"Process exited with code: {proc.returncode}")
        
        # Check both stdout and stderr for the message
        output = stdout + stderr
        if "Ctrl+C received, closing application" in output:
            print("✅ SUCCESS: Ctrl+C handling works correctly")
            return True
        else:
            print("⚠️  WARNING: No Ctrl+C message found in output")
            print("STDOUT:", stdout)
            print("STDERR:", stderr)
            return False
            
    except subprocess.TimeoutExpired:
        print("❌ FAILURE: Process did not terminate within timeout")
        proc.kill()
        return False

if __name__ == "__main__":
    success = test_ctrl_c()
    sys.exit(0 if success else 1)
