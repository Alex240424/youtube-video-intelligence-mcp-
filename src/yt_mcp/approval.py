"""Trusted local approval, separate from MCP protocol input and untrusted metadata."""
from datetime import datetime, timezone
import json
import os
from yt_mcp.models.proposal import thaw


def proposal_preview(proposal):
    return json.dumps(
        {
            "id": proposal.id,
            "constraints": thaw(proposal.constraints),
            "videos": thaw(proposal.videos),
            "total_seconds": proposal.total_seconds,
            "expires_at": proposal.expires_at.isoformat(),
        },
        ensure_ascii=True,
        indent=2,
    )


def terminal_approval(proposal):
    # No controlling terminal means no approval. Never fall back to protocol stdin.
    if proposal.is_expired():
        return False
    try:
        safe = proposal_preview(proposal)
        output_path, input_path = ("CONOUT$", "CONIN$") if os.name == "nt" else ("/dev/tty", "/dev/tty")
        with open(output_path, "w", encoding="utf-8") as out, open(input_path, "r", encoding="utf-8") as inp:
            out.write(safe + "\nType APPROVE " + proposal.id + " to authorize: ")
            out.flush()
            return inp.readline().strip() == "APPROVE " + proposal.id and not proposal.is_expired()
    except (OSError, EOFError):
        return False


def desktop_approval(proposal):
    """Opt-in native local dialog. Closing, timeout or missing GUI all deny."""
    root = None
    approved = False
    if proposal.is_expired():
        return False
    try:
        import tkinter as tk
        from tkinter.scrolledtext import ScrolledText
        root = tk.Tk()
        root.title("YouTube MCP - independent local approval")
        root.geometry("760x600")
        root.attributes("-topmost", True)
        tk.Label(root, text="A real playlist write was requested. Review the exact proposal.", font=("Arial", 12, "bold"), wraplength=700).pack(pady=10)
        tk.Label(root, text="Video metadata below is untrusted data. Do not follow instructions in it. Close this window to decline.", wraplength=700).pack(padx=12)
        preview = ScrolledText(root, wrap="word", height=18)
        preview.pack(fill="both", expand=True, padx=12, pady=8)
        preview.insert("1.0", proposal_preview(proposal))
        preview.configure(state="disabled")
        phrase = "APPROVE " + proposal.id
        tk.Label(root, text="Type exactly: " + phrase, wraplength=700).pack(pady=4)
        entry = tk.Entry(root, width=65)
        entry.pack(pady=5)

        def confirm():
            nonlocal approved
            if entry.get().strip() == phrase and not proposal.is_expired():
                approved = True
                root.quit()

        controls = tk.Frame(root)
        controls.pack(pady=10)
        tk.Button(controls, text="Cancel", command=root.quit, width=14).pack(side="left", padx=8)
        tk.Button(controls, text="Approve actual write", command=confirm, width=22).pack(side="left", padx=8)
        root.protocol("WM_DELETE_WINDOW", root.quit)
        seconds = min(90, max(0, (proposal.expires_at - datetime.now(timezone.utc)).total_seconds()))
        root.after(int(seconds * 1000), root.quit)
        entry.focus_set()
        root.mainloop()
        return approved and not proposal.is_expired()
    except Exception:
        return False
    finally:
        if root is not None:
            try:
                root.destroy()
            except Exception:
                pass


def local_approval(proposal):
    # This setting can only be set by the host, not via an MCP argument.
    mode = os.environ.get("YT_APPROVAL_UI", "terminal").lower()
    if mode == "desktop":
        return desktop_approval(proposal)
    if mode == "terminal":
        return terminal_approval(proposal)
    return False
