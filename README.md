# On the Opportunities and Risks of Frontier Models for 3D Modeling, Computational Design and Robotics

- **Project page:** [https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/)
- **Paper PDF (361 pages, 3.9 MB):** [https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/paper.pdf](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/paper.pdf)
- **Paper summary page:** [https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/paper.html](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/paper.html)
- **Case archive (GitHub):** [https://github.com/Frank-ZY-Dou/awesome-ai-3d-modeling-robotics](https://github.com/Frank-ZY-Dou/awesome-ai-3d-modeling-robotics)
- **Research group:** [Computational Design and Fabrication Group (CDFG), MIT CSAIL](https://cdfg.csail.mit.edu/)

## Authors

Zhiyang Dou, Jamison Meindl, Akihisa Watanabe, Anna Deng, Tianyu Huang, Igor Sadalski, Harrison Liang, Minghao Guo, Benjamin Tod Jones, Wojciech Matusik

Computational Design and Fabrication Group (CDFG), MIT CSAIL

## Abstract

Recent frontier multimodal models, including GPT-6 Astra, GPT-6.2 Astra and GPT-6.3 Astra, Claude Opus 5.5 and Fable 5.2, and Gemini 4 Argon and Carbon, exhibit capabilities in 3D modeling, computational design and robotics that earlier models lacked. The most current evidence of these capabilities comes from public demonstrations and vendor reports, which appear well before peer-reviewed evaluations. This survey collects and verifies 2487 public posts and their accompanying benchmark evaluations across 1066 cases to assess what these models can reliably accomplish and where human expertise remains necessary. It is maintained as a live record that is updated as new results appear. The record shows that *3D spatial perception, geometric reasoning and scene understanding have advanced substantially over previous model generations*, and it supports three findings about what this advance means in practice. First, frontier models are now effective drafting tools for 3D and CAD work: they produce editable scenes and parametric assemblies containing hundreds of verified solids and improve substantially over prior generations on standardized CAD benchmarks, although confirming conformance to tolerances and manufacturability requires further evaluation. Second, in robotics, models are most effective in offline development, where they synthesize controllers in simulation for subsequent deployment on hardware. This is because multi-second inference latency precludes fast closed-loop control and online action selection succeeds on coarse manipulation but rarely on precise, contact-rich tasks. Third, reported performance depends substantially on the software interfaces connecting a model to its tools, so benchmark results characterize complete model and harness systems rather than models in isolation. We organize this evidence by interface, development mode and feedback mechanism, identify applications where these models already alter practice, and outline the open problems in physical safety, attribution and evaluation that must be resolved before real-world adoption.

## What is hosted here

This repository publishes the live survey website and full PDF on GitHub Pages:

- **Full paper PDF (`paper.pdf`):** Complete 361-page report (3.9 MB, searchable text, clickable references, and the full Appendix C post index), paired with a lightweight abstract landing page (`paper.html`) and Highwire Press citation metadata for search engines and Google Scholar.
- **Interactive paper reader (`index.html`):** Full HTML version of the paper with section navigation, vector figures, tables, and clickable citations.
- **Benchmark dashboard (`#view-stats`):** Quantitative comparisons across 148 benchmark suites in 3D reconstruction, parametric CAD, robotics, animation, reverse engineering, and video and audio understanding.
- **Case archive (`#view-gallery`):** Searchable index of 1066 verified cases across six domains (583 in 3D modeling, 59 in CAD, 152 in robotics, 147 in animation, 13 in reverse engineering, and 112 in audio). In each category, cases made with the newest model (GPT-6.3 Astra) come first, then the rest by public verifiability: Rank 1 (runnable code, 253 cases), Rank 2 (interactive web link, 271 cases), and Rank 3 (demonstration media only, 542 cases). Raw demonstration media and source links are maintained in [Frank-ZY-Dou/awesome-ai-3d-modeling-robotics](https://github.com/Frank-ZY-Dou/awesome-ai-3d-modeling-robotics).

## Repository layout

```text
.
├── paper.pdf               # Full survey report PDF (361 pages, 3.9 MB)
├── paper.html              # Lightweight abstract and citation landing page
├── index.html              # Interactive survey portal (paper, benchmarks, case archive, PDF viewer)
├── sitemap.xml             # Search engine sitemap (portal, summary page, PDF)
├── robots.txt              # Crawler policy and sitemap pointer
├── css/style.css           # Site styles
├── js/                     # Shared reader scripts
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

To rebuild `index.html`, `paper.html`, `sitemap.xml`, and `robots.txt` from the LaTeX paper source:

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
