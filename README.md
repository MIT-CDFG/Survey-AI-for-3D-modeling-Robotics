# On the Opportunities and Risks of Frontier Models for 3D Modeling, Computational Design and Robotics

- **Project page:** [https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/)
- **Paper PDF (404 pages, 4.3 MB):** [https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/paper.pdf](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/paper.pdf)
- **Paper summary page:** [https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/paper.html](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/paper.html)
- **Case archive (GitHub):** [https://github.com/Frank-ZY-Dou/awesome-ai-3d-modeling-robotics](https://github.com/Frank-ZY-Dou/awesome-ai-3d-modeling-robotics)
- **Research group:** [Computational Design and Fabrication Group (CDFG), MIT CSAIL](https://cdfg.csail.mit.edu/)

## Authors

Zhiyang Dou, Jamison Meindl, Akihisa Watanabe, Anna Deng, Tianyu Huang, Igor Sadalski, Harrison Liang, Minghao Guo, Benjamin Tod Jones, Wojciech Matusik

Computational Design and Fabrication Group (CDFG), MIT CSAIL

## Abstract

Recent frontier multimodal models, including GPT-6 Astra, GPT-6.2 Astra and GPT-6.3 Astra, Claude Opus 5.5 and Fable 5.2, and Gemini 4 Argon and Carbon, exhibit capabilities in 3D modeling, computational design and robotics that earlier models lacked. The most current evidence of these capabilities comes from public demonstrations and vendor reports, which appear well before peer-reviewed evaluations. This survey collects and verifies 2786 public posts and their accompanying benchmark evaluations across 1213 cases to assess what these models can reliably accomplish and where human expertise remains necessary. It is maintained as a live record that is updated as new results appear. The record shows that *3D spatial perception, geometric reasoning and scene understanding have advanced substantially over previous model generations*, and it supports three findings about what this advance means in practice. First, frontier models are now effective drafting tools for 3D and CAD work: they produce editable scenes and parametric assemblies containing hundreds of verified solids and improve substantially over prior generations on standardized CAD benchmarks, although confirming conformance to tolerances and manufacturability requires further evaluation. Second, in robotics, models are most effective in offline development, where they synthesize controllers in simulation for subsequent deployment on hardware. This is because multi-second inference latency precludes fast closed-loop control and online action selection succeeds on coarse manipulation but rarely on precise, contact-rich tasks. Third, reported performance depends substantially on the software interfaces connecting a model to its tools, so benchmark results characterize complete model and harness systems rather than models in isolation. We organize this evidence by interface, development mode and feedback mechanism, identify applications where these models already alter practice, and outline the open problems in physical safety, attribution and evaluation that must be resolved before real-world adoption.

## Explore the survey

- [Read the paper](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/#view-html) online, open the [summary and citation](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/paper.html) or download the [full PDF](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/paper.pdf). The searchable 404-page report (4.3 MB) includes the complete post index in Appendix C.
- [Browse 1,213 cases](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/#view-gallery) by domain, evidence, model or author. The seven domains cover 3D modeling (642), design and CAD (68), robot control (175), animation (157), reverse engineering (13), audio (116) and video generation (42).
- [Explore Games](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/#domain-games) by genre or by the work involved, including animation, sound and reverse engineering. Select **Has a demo link** to find interactive projects, including those with public code. Each case keeps its original domain and counts once in the archive.
- [Compare 214 evaluations](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/#view-stats) across five areas. Search within reported scores, sources and test setups. The [GPT-6.3 filter](https://mit-cdfg.github.io/Survey-AI-for-3D-modeling-Robotics/#benchmarks?model=gpt-6.3) shows 92 entries with reported results for GPT-6.3 Astra. A filtered URL preserves the search and area when shared.
- [Contribute a case, a result or a correction](https://github.com/Frank-ZY-Dou/awesome-ai-3d-modeling-robotics/blob/main/CONTRIBUTING.md) to the companion archive. Link the creator’s original work.

In each subsection the case archive lists Rank 1 first, then Rank 2 and Rank 3, with the most recently released models first within each rank. The evidence rank distinguishes public implementations (Rank 1, 317 cases), interactive demos (Rank 2, 312 cases) and recorded demonstrations (Rank 3, 584 cases). It measures what readers can inspect. Results may depend on the tools and test setup.

## Repository layout

```text
.
├── paper.pdf               # Full survey report PDF (404 pages, 4.3 MB)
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
