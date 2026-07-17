"""Desktop GUI for the Script Clips XML Generator.

Lets the user pick a shot-list script and a Premiere-exported source
XML, generates the output XML, and displays a visual integrity report:
timestamp counts, per-section clip counts, and any parse/build issues.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .premiere_xml import load_premiere_xml
from .script_parser import parse_script
from .verifier import VerificationReport, build_report
from .xml_builder import build_output_xml, write

COLOR_OK = "#1a7f37"
COLOR_FAIL = "#cf222e"
COLOR_MUTED = "#57606a"


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Script Clips XML Generator")
        self.geometry("880x640")
        self.minsize(720, 520)

        self.script_path = tk.StringVar()
        self.premiere_xml_path = tk.StringVar()
        self.status_var = tk.StringVar(value="Pick a script and a source XML, then Generate.")

        self._build_widgets()

    def _build_widgets(self) -> None:
        pad = {"padx": 8, "pady": 6}

        picker_frame = ttk.Frame(self)
        picker_frame.pack(fill="x", **pad)

        ttk.Label(picker_frame, text="Shot list script (.txt):").grid(row=0, column=0, sticky="w")
        ttk.Entry(picker_frame, textvariable=self.script_path, width=70).grid(
            row=0, column=1, sticky="we", padx=4
        )
        ttk.Button(picker_frame, text="Browse...", command=self._pick_script).grid(
            row=0, column=2
        )

        ttk.Label(picker_frame, text="Premiere source XML:").grid(row=1, column=0, sticky="w")
        ttk.Entry(picker_frame, textvariable=self.premiere_xml_path, width=70).grid(
            row=1, column=1, sticky="we", padx=4
        )
        ttk.Button(picker_frame, text="Browse...", command=self._pick_premiere_xml).grid(
            row=1, column=2
        )
        picker_frame.columnconfigure(1, weight=1)

        ttk.Button(self, text="Generate Clips XML", command=self._generate).pack(
            anchor="w", **pad
        )

        self.summary_label = ttk.Label(
            self, textvariable=self.status_var, font=("TkDefaultFont", 11, "bold")
        )
        self.summary_label.pack(fill="x", **pad)

        columns = ("section", "script_count", "xml_count", "status")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=8)
        self.tree.heading("section", text="Section")
        self.tree.heading("script_count", text="Clips in script")
        self.tree.heading("xml_count", text="Clips in XML")
        self.tree.heading("status", text="Status")
        self.tree.column("script_count", width=120, anchor="center")
        self.tree.column("xml_count", width=120, anchor="center")
        self.tree.column("status", width=100, anchor="center")
        self.tree.tag_configure("ok", foreground=COLOR_OK)
        self.tree.tag_configure("fail", foreground=COLOR_FAIL)
        self.tree.pack(fill="x", **pad)

        ttk.Label(self, text="Details:").pack(anchor="w", padx=8)
        log_frame = ttk.Frame(self)
        log_frame.pack(fill="both", expand=True, **pad)
        self.log = tk.Text(log_frame, wrap="word", height=12, state="disabled")
        scrollbar = ttk.Scrollbar(log_frame, command=self.log.yview)
        self.log.configure(yscrollcommand=scrollbar.set)
        self.log.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.log.tag_configure("ok", foreground=COLOR_OK)
        self.log.tag_configure("fail", foreground=COLOR_FAIL)
        self.log.tag_configure("muted", foreground=COLOR_MUTED)

    def _pick_script(self) -> None:
        path = filedialog.askopenfilename(
            title="Choose shot list script",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if path:
            self.script_path.set(path)

    def _pick_premiere_xml(self) -> None:
        path = filedialog.askopenfilename(
            title="Choose Premiere-exported XML",
            filetypes=[("XML files", "*.xml"), ("All files", "*.*")],
        )
        if path:
            self.premiere_xml_path.set(path)

    def _log(self, text: str, tag: str | None = None) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n", tag or ())
        self.log.configure(state="disabled")

    def _generate(self) -> None:
        script_path = self.script_path.get().strip()
        premiere_xml_path = self.premiere_xml_path.get().strip()
        if not script_path or not premiere_xml_path:
            messagebox.showerror("Missing input", "Choose both a script and a source XML first.")
            return

        output_path = filedialog.asksaveasfilename(
            title="Save generated XML as",
            defaultextension=".xml",
            filetypes=[("XML files", "*.xml")],
        )
        if not output_path:
            return

        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")
        for row in self.tree.get_children():
            self.tree.delete(row)

        try:
            with open(script_path, "r", encoding="utf-8") as handle:
                script_text = handle.read()
            parse_result = parse_script(script_text)
            project = load_premiere_xml(premiere_xml_path)
            build_result = build_output_xml(parse_result, project)
            write(build_result.xml_root, output_path)
            report = build_report(parse_result, build_result, output_path)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Generation failed", str(exc))
            self.status_var.set(f"Failed: {exc}")
            return

        self._render_report(report)

    def _render_report(self, report: VerificationReport) -> None:
        overall = "PASS" if report.ok else "FAIL"
        self.status_var.set(
            f"Status: {overall}  |  Timestamps found: {report.script_timestamp_count}"
            f"  |  Clips in script: {report.script_clip_count}"
            f"  |  Clip items in XML: {report.xml_total_clipitems}"
        )
        self.summary_label.configure(foreground=COLOR_OK if report.ok else COLOR_FAIL)

        for section in report.sections:
            tag = "ok" if section.match else "fail"
            self.tree.insert(
                "",
                "end",
                values=(
                    section.name,
                    section.script_clip_count,
                    section.xml_clip_count,
                    "OK" if section.match else "MISMATCH",
                ),
                tags=(tag,),
            )

        self._log(
            f"Timestamp count consistency: "
            f"{report.script_timestamp_count} found vs "
            f"{report.expected_timestamp_count} expected "
            f"({'consistent' if report.timestamp_count_consistent else 'INCONSISTENT'})",
            "ok" if report.timestamp_count_consistent else "fail",
        )
        self._log(
            f"Output XML well-formed: {'yes' if report.xml_well_formed else 'no'}",
            "ok" if report.xml_well_formed else "fail",
        )
        if report.xml_read_error:
            self._log(f"  XML read error: {report.xml_read_error}", "fail")

        if report.parse_issues:
            self._log("Script parse issues:", "fail")
            for issue in report.parse_issues:
                self._log(f"  - {issue}", "fail")
        else:
            self._log("No script parse issues.", "muted")

        if report.build_issues:
            self._log("Clip build issues:", "fail")
            for issue in report.build_issues:
                self._log(f"  - {issue}", "fail")
        else:
            self._log("No clip build issues.", "muted")


def main() -> None:
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
