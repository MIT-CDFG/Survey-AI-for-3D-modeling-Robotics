# On the Opportunities and Risks of Frontier Models for 3D Modeling, Computational Design and Robotics

- **Project page:** [https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/)
- **Paper PDF (370 pages, 4.0 MB):** [https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/paper.pdf](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/paper.pdf)
- **Paper summary page:** [https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/paper.html](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/paper.html)
- **Case archive (GitHub):** [https://github.com/Frank-ZY-Dou/awesome-ai-3d-modeling-robotics](https://github.com/Frank-ZY-Dou/awesome-ai-3d-modeling-robotics)
- **Research group:** [Computational Design and Fabrication Group (CDFG), MIT CSAIL](https://cdfg.csail.mit.edu/)

## Authors

Zhiyang Dou, Jamison Meindl, Akihisa Watanabe, Anna Deng, Tianyu Huang, Igor Sadalski, Harrison Liang, Minghao Guo, Benjamin Tod Jones, Wojciech Matusik

Computational Design and Fabrication Group (CDFG), MIT CSAIL

## Abstract

Frontier multimodal models can build editable 3D scenes, generate parametric computer-aided design (CAD) assemblies, and control robots. A successful demonstration rarely reveals how many attempts failed or how much work a person did to correct the result. In this living survey, we group 2555 public posts into 1110 cases in 3D modeling, industrial design and CAD, robot control, animation, reverse engineering, and audio. We compare the evidence from these cases with published evaluations of models including GPT-6 Astra, GPT-6.2 Astra, GPT-6.3 Astra, Claude Opus 5.5, Claude Fable 5.2, and Gemini 4 Argon and Carbon. On 100 FreeCAD tasks, GPT-6 Astra with Codex earned a mean reward of nearly 85 percent but received full credit on only 45 tasks. Even a perfect score leaves open whether the parts will fit after fabrication. In robotics, a controller developed in simulation can run locally without waiting for the model to respond at each step. When a model chooses actions during a task, its success depends in part on the camera views and controls it can use. We document these differences in test conditions and identify where claims about precision, safety, and reliability still lack independent evidence.

## Explore the survey

- [Read the paper](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/#view-html) online, open the [summary and citation](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/paper.html) or download the [full PDF](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/paper.pdf). The searchable 370-page report (4.0 MB) includes the complete post index in Appendix C.
- [Browse 1,110 cases](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/#view-gallery) by domain, evidence, model or author. The six domains cover 3D modeling (599), design and CAD (61), robot control (166), animation (156), reverse engineering (13) and audio (115).
- [Explore Games](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/#domain-games) by genre or by the work involved, including animation, sound and reverse engineering. Select **Has a demo link** to find interactive projects, including those with public code. Each case keeps its original domain and counts once in the archive.
- [Compare 171 evaluations](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/#view-stats) across five areas. Search within reported scores, sources and test setups. The [GPT-6.3 filter](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/#benchmarks?model=gpt-6.3) selects 66 entries with a reported outcome for the task. A filtered URL preserves the search and area when shared.
- [Contribute a case, a result or a correction](https://github.com/Frank-ZY-Dou/awesome-ai-3d-modeling-robotics/blob/main/CONTRIBUTING.md) to the companion archive. Link the creator’s original work.

The case archive shows the newest model first in each subsection. The evidence rank distinguishes public implementations (Rank 1, 269 cases), interactive demos (Rank 2, 288 cases) and recorded demonstrations (Rank 3, 553 cases). It measures what readers can inspect. Results may depend on the tools and test setup.

## Repository layout

```text
.
├── paper.pdf               # Full survey report PDF (370 pages, 4.0 MB)
├── paper.html              # Lightweight abstract and citation landing page
├── index.html              # Interactive survey portal (paper, benchmarks, case archive, PDF viewer)
├── sitemap.xml             # Search engine sitemap (portal, summary page, PDF)
├── robots.txt              # Crawler policy and sitemap pointer
├── css/                    # Paper and evidence browser styles
├── js/                     # Reader, benchmark filters and page views
├── fonts/                  # Local Linux Libertine, Biolinum, and Inconsolata fonts
├── assets/                 # Figures, gallery stills, tool thumbnails, and logos
└── build_website.py        # Static site, paper.html, sitemap, and robots generator
```

## Local preview and rebuild

```bash
git clone https://github.com/MIT-CDFG/Survey-AI-for-3D-modeling-Robotics.git
cd Survey-AI-for-3D-modeling-Robotics
python3 -m http.server 8000
```

Open `http://localhost:8000` for the interactive portal, `http://localhost:8000/paper.html` for the paper landing page, or `http://localhost:8000/paper.pdf` for the PDF.

The static preview needs only this repository. Rebuilding also requires the LaTeX source and its compiled auxiliary files. The generator looks for a sibling `astra-paper` directory. To use a local archive, place `awesome-ai-3d-modeling-robotics` alongside it or set `SURVEY_ARCHIVE_README` to the README path. Then run the generator.

```bash
python3 build_website.py
```

## Citation

```bibtex
@misc{dou2026frontier3drobotics,
  title={On the Opportunities and Risks of Frontier Models for {3D} Modeling, Computational Design and Robotics},
  author={Dou, Zhiyang and Meindl, Jamison and Watanabe, Akihisa and Deng, Anna and Huang, Tianyu and Sadalski, Igor and Liang, Harrison and Guo, Minghao and Jones, Benjamin Tod and Matusik, Wojciech},
  year={2026},
  month={September},
  howpublished={Computational Design and Fabrication Group (CDFG), MIT CSAIL},
  url={https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/},
  note={Living survey, updated December 2026}
}
```

Maintained by the Computational Design and Fabrication Group (CDFG), MIT CSAIL.
