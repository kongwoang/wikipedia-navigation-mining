"""Build a standalone pdfLaTeX starter from the team's current cover and style."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports/final_report_original_template"
OUTPUT = ROOT / "templates/HUST_SoICT_Report_Template.zip"

METADATA = r"""\newcommand{\UniversityName}{HANOI UNIVERSITY OF SCIENCE AND TECHNOLOGY}
\newcommand{\SchoolName}{School of Information and Communications Technology}
\newcommand{\ReportKind}{FINAL PROJECT REPORT}
\newcommand{\CourseName}{COURSE NAME -- COURSE CODE}
\newcommand{\ProjectTitle}{Your Project Title}
\newcommand{\ProjectSubtitle}{A short subtitle describing the project}
\newcommand{\ProjectAuthors}{Author One, Author Two, Author Three, Author Four}
\newcommand{\ProjectMembers}{%
  \memberrow{{Author One}{000000001}}{{Author Two}{000000002}}
  \membergap
  \memberrow{{Author Three}{000000003}}{{Author Four}{000000004}}}
\newcommand{\LecturerName}{Lecturer Name}
\newcommand{\PlaceDate}{Hanoi, Month Year}
"""

MAIN = r"""\begin{document}
\input{cover}
\pagenumbering{roman}
\hypersetup{pageanchor=true}
\chapter*{Abstract}
\addcontentsline{toc}{chapter}{Abstract}
\input{abstract}
\clearpage
\begingroup
\setlength{\parskip}{0pt}
\tableofcontents
% Uncomment the lists you need.
% \listoffigures
% \listoftables
% \listofalgorithms
\endgroup
\clearpage
\pagenumbering{arabic}
\input{introduction}
\input{methods}
\input{results}
\input{conclusion}
\appendix
\input{appendix}
\input{references}
\end{document}
"""

CHAPTERS = {
    "abstract.tex": r"""Describe the question, method, main result and its main limitation.

\noindent\textbf{Keywords.} Keyword one, keyword two, keyword three.
""",
    "introduction.tex": r"""\chapter{Introduction}
\section{Motivation}
Describe the problem, who faces it and why it matters.
\section{Related work}
Cite the relevant evidence~\cite{example} and explain what remains unclear.
\section{Objectives}
State the questions and the scope of the project.
""",
    "methods.tex": r"""\chapter{Methods}
\section{Design}
Explain the inputs, the choices made and the steps in Figure~\ref{fig:workflow}.
\begin{figure}[H]
\centering
\begin{tikzpicture}[every node/.style={draw=ink,rounded corners,minimum width=3cm,minimum height=1cm}]
\node (a) at (0,0) {Input};
\node (b) at (4,0) {Method};
\node (c) at (8,0) {Output};
\draw[->,thick,sea] (a) -- (b);
\draw[->,thick,sea] (b) -- (c);
\end{tikzpicture}
% Or replace the tikzpicture above with \includegraphics[width=.8\linewidth]{your-figure.pdf}
\caption{Project workflow}\label{fig:workflow}
\end{figure}
\section{Evaluation}
Define the criteria and explain how to reproduce the comparison.
""",
    "results.tex": r"""\chapter{Results and Discussion}
\section{Main comparison}
Explain the pattern in Table~\ref{tab:comparison}.
\begin{table}[H]
\centering
\caption{Comparison of methods}\label{tab:comparison}
\begin{tabularx}{.9\linewidth}{@{}Yrr@{}}
\toprule
Method & Metric A & Metric B\\ \midrule
Baseline & --- & ---\\
Proposed method & --- & ---\\ \bottomrule
\end{tabularx}
\end{table}
\section{Limitations}
Describe a failure case and how it affects the interpretation.
""",
    "conclusion.tex": r"""\chapter{Conclusion}
Answer the questions, summarize the evidence and identify a next step.
""",
    "appendix.tex": r"""\chapter{Reproducibility}
Record software versions, data sources and commands for the experiments.
""",
    "references.tex": r"""\begin{thebibliography}{9}
\bibitem{example} Author. \emph{Title of the work}. Venue, year.
\end{thebibliography}
""",
}

GUIDE = r"""# Mẫu báo cáo HUST / SoICT

Tải nguyên tệp ZIP lên Overleaf bằng New Project → Upload Project.
Chọn main.tex làm tài liệu chính và pdfLaTeX làm trình biên dịch.
Trên máy cá nhân, giải nén và chạy lệnh sau ba lần tại thư mục chứa main.tex
với TeX Live đầy đủ để cập nhật mục lục và tham chiếu.

    pdflatex -interaction=nonstopmode -halt-on-error main.tex

## Đổi thông tin bìa

1. Sửa metadata.tex để thay tên môn, đề tài, sinh viên, giảng viên và thời gian.
   ProjectAuthors là danh sách tác giả trong thuộc tính PDF. Để trống nội dung
   của ProjectSubtitle nếu đề tài không có phụ đề.
2. Giữ nguyên đường dẫn report_assets/logo-soict-hust-1-1.png. Tệp cover.tex
   điều khiển cỡ chữ, lề riêng của bìa và khoảng cách giữa các khối.
3. Mẫu mặc định có bốn người. Nếu làm một mình, thay toàn bộ định nghĩa
   ProjectMembers bằng dòng sau.

       \newcommand{\ProjectMembers}{\member{Full Name}{000000001}\par}

   Nhóm hai người chỉ giữ hàng đầu tiên, bỏ membergap và hàng thứ hai.
   Nhóm ba người giữ membergap và thay hàng thứ hai bằng một member căn giữa.

       \newcommand{\ProjectMembers}{%
         \memberrow{{First Name}{000000001}}{{Second Name}{000000002}}
         \membergap
         \member{Third Name}{000000003}\par}

## Viết nội dung

- Thay nội dung mẫu trong abstract.tex và từng chương. Thêm hoặc bớt chương
  bằng lệnh \input trong main.tex. Mở dấu % ở các danh mục hình, bảng và
  thuật toán nếu cần. Cập nhật trích dẫn trong references.tex.
- Mẫu dùng tiếng Anh. Với cụm từ tiếng Việt có dấu, dùng \vi{Đại học Bách khoa Hà Nội}.
  Giữ ProjectAuthors và các trường siêu dữ liệu PDF ở dạng văn bản thuần.
- Đặt ảnh trong report_assets. Ví dụ hình ở methods.tex và bảng ở results.tex.
  Dùng \&, \%, \_ cho ký tự đặc biệt. Kiểm tra lại bìa nếu tiêu đề dài nhiều dòng.
"""

def build():
    style = (REPORT / "main.tex").read_text().split(r"\newcommand{\projecturl}", 1)[0]
    assert r"\input{metadata}" in style and r"\begin{document}" not in style
    contents = {"main.tex": style + MAIN, "metadata.tex": METADATA, "README.md": GUIDE, **CHAPTERS}
    files = {name: content.encode() for name, content in contents.items()}
    for name in ("cover.tex", "report_assets/logo-soict-hust-1-1.png"):
        files[name] = (REPORT / name).read_bytes()
    OUTPUT.parent.mkdir(exist_ok=True)
    with ZipFile(OUTPUT, "w") as archive:
        for name, content in sorted(files.items()):
            entry = ZipInfo(name, (2026, 12, 13, 0, 0, 0))
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, content, compress_type=ZIP_DEFLATED)
    print(OUTPUT)


if __name__ == "__main__":
    build()
