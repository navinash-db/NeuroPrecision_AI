---
title: "NeuroPrecision AI: An Integrated Multi-Model Framework for Automated Brain Tumor Detection, Pixel-Level Segmentation, and AI-Driven Clinical Interpretation from MRI Scans"
tags:
  - brain tumor detection
  - deep learning
  - medical image analysis
  - YOLOv26
  - U-Net
  - MRI segmentation
  - MedGemma
  - healthcare AI
authors:
  - name: Y. Angeline Gnana Prakasi
    affiliation: 1
  - name: D. B. Navinash
    affiliation: 1
  - name: S. Nowfal
    affiliation: 1
  - name: K. Prasanna Venkatesh
    affiliation: 1
affiliations:
  - index: 1
    name: Department of Information Technology, Meenakshi College of Engineering, Chennai, India
date: 25 April 2026
bibliography: paper.bib
---

# Summary

Hours pass when specialists review MRI images one by one. Skill gaps appear across hospitals, delaying diagnoses without warning. Even experienced radiologists disagree now and then, their eyes catching different details. **NeuroPrecision AI** is an integrated, full-stack medical AI platform built to detect, trace, and report tumor regions in brain MRI scans with minimal human input. Deep inside the system, layers of neural networks operate together in sequence, each feeding into the next without interruption.

YOLOv26-seg moves fast across MRI slices, spotting abnormal areas where tumors might hide and categorizing them into four groups — Glioma, Meningioma, Pituitary, or no tumor — achieving 85.14% mAP@0.5. Following detection, a dual-output U-Net linked to EfficientNet-B4 outlines tumor boundaries at pixel level while simultaneously classifying tumor type, capturing measures such as volume, edge contour, and circularity (Dice ≈ 0.87 for Glioma). A clinical interpretation step then follows, powered by MedGemma-4b-it, which translates earlier outputs into clear clinical descriptions resembling notes written by a junior doctor during rounds. Hidden beneath a FastAPI-powered backend with AES-256-CBC encryption, a Streamlit frontend allows smooth uploading of scans and patient records, handling data efficiently and producing structured PDF reports on request.

# Statement of Need

Brain tumor diagnosis from MRI relies heavily on expert radiologists, a resource that is scarce in rural and developing healthcare settings. Fatigue, pressure, and interobserver variability among radiologists can lead to missed or delayed diagnoses, with severe downstream consequences for patient outcomes. Although individual deep learning components for tumor detection and segmentation have been proposed in prior literature [@havaei2017; @pereira2016; @bhatt2022], no open, unified platform currently integrates detection, pixel-level segmentation, and AI-driven narrative clinical reporting into a single deployable system.

NeuroPrecision AI addresses this gap. It is designed for imaging specialists and neurologists who need a reliable, consistent, and fast second opinion, particularly in settings where trained radiologists are stretched thin. The platform handles the full diagnostic pipeline — from raw MRI upload through detection, segmentation, and clinical report generation — without requiring the user to stitch together separate tools. It targets hospitals, diagnostic centers, and research institutions seeking to reduce diagnostic turnaround time while maintaining clinical-grade precision.

# State of the Field

Several tools address subsets of the brain tumor analysis pipeline. The BRATS benchmark [@menze2015] and associated models handle segmentation in a research context but are not deployed as end-to-end clinical platforms. YOLOv5-based tumor detection [@bhatt2022] has demonstrated fast localization but does not incorporate segmentation or report generation. Standard U-Net variants [@ronneberger2015; @zhou2020] excel at pixel-level segmentation but require separate upstream detection and downstream reporting steps. MedGemma [@medgemma2024] provides multimodal clinical language capabilities but is not integrated into an imaging pipeline.

NeuroPrecision AI differs by combining all three stages — detection with YOLOv26-seg, segmentation with a dual-output EfficientNet-B4 U-Net, and narrative report generation with MedGemma-4b-it — within one secured, web-accessible system. Unlike standalone research models, it also includes patient record management, OCR-based document ingestion, and exportable PDF reports, making it suitable for deployment in real clinical environments.

# Software Design

NeuroPrecision AI is organized as a three-tier architecture: a Streamlit frontend, a FastAPI REST backend, and a sequential AI inference pipeline.

**Detection Layer (YOLOv26-seg).** The detection module uses an adapted YOLOv26x with segmentation capability, trained from scratch on 963 annotated brain MRI images across four classes (Glioma, Meningioma, Pituitary, No Tumor). Training used dual NVIDIA Tesla T4 GPUs with Distributed Data Parallel, AdamW optimizer (lr=0.001), batch size 24, image size 640×640, and 200 epochs. RandAugment was applied for data diversity. At inference, detections below 0.10 confidence are filtered before non-maximum suppression. This design choice prioritizes speed and real-time applicability over ensemble approaches.

**Segmentation Layer (Dual-Output U-Net).** The segmentation module uses an EfficientNet-B4 encoder as a backbone within a U-Net encoder-decoder structure, with skip connections preserving spatial detail. Outputs are binary masks at 512×512 resolution. The dual-head design simultaneously produces a segmentation mask and a classification label, reducing inference latency compared to running two separate models. The model was trained on 3,064 MATLAB-format MRI slices (80/20 train-validation split), with Albumentations-based augmentation. This yielded Dice ≈ 0.87 and IoU ≈ 0.82 on Glioma cases.

**Interpretation Layer (MedGemma-4b-it).** After segmentation, derived geometric metrics (area, perimeter, circularity, intensity) are passed alongside the scan to MedGemma-4b-it via a Flask microservice. MedGemma generates structured clinical summaries resembling a junior doctor's notes, including differential considerations and follow-up suggestions. This layer was chosen because it handles text-only inputs gracefully when image quality is poor, using OCR-extracted prior records as supplementary context.

**Security and Reporting.** All patient data is encrypted at rest and in transit using AES-256-CBC. CORS and form validation are enforced at every API boundary. OCR-based ingestion is handled by pdfplumber for digital documents and Tesseract for scanned pages. Reports are generated via ReportLab as structured PDFs bundling visuals, measurements, and clinical summaries.

The key design trade-off was choosing a sequential pipeline over parallel model invocation. Sequencing ensures each layer receives enriched output of the prior stage, improving report coherence at the cost of a modest latency increase. For clinical workflows where a few additional seconds are acceptable, this trade-off is appropriate.

# Research Impact Statement

NeuroPrecision AI was built and validated as a complete undergraduate final-year project at Meenakshi College of Engineering. The system has been validated on two publicly available datasets: a Kaggle brain tumor MRI dataset (963 images for YOLO) and a MATLAB-format dataset of 3,064 MRI slices for U-Net training, both widely used benchmarks in the medical imaging community. Key results — mAP@0.5 of 85.14% for detection and Dice ≈ 0.87 for glioma segmentation — are reproducible using the documented training configurations. The platform demonstrates that an end-to-end clinical AI pipeline can be built with open-source components (Ultralytics, PyTorch, FastAPI, Hugging Face, Streamlit), lowering the barrier for similar deployments in resource-constrained settings. Planned next steps include prospective radiologist review for clinical validation and expansion to multi-modal MRI inputs (T2, FLAIR).

# AI Usage Disclosure

Generative AI tools were used during the development of NeuroPrecision AI in the following ways. The MedGemma-4b-it model was used as a core inference component for generating clinical report text; its outputs were reviewed by the development team for coherence and appropriateness against clinical standards. No generative AI was used in the authoring of this paper. All code was written by the authors, with standard documentation and library references consulted throughout. The correctness of AI-generated clinical summaries produced by MedGemma was assessed qualitatively by comparing outputs against expected clinical descriptions for known tumor types in the validation dataset.

# Acknowledgements

The authors thank the Kaggle community for sharing brain tumor MRI datasets that formed the foundation of this work. Progress was made possible by open-source efforts behind Ultralytics [@jocher2023], PyTorch, FastAPI, and Hugging Face. The authors also thank Meenakshi College of Engineering for providing computational infrastructure and research guidance.

# References

[@havaei2017]: M. Havaei et al., "Brain tumor segmentation with deep neural networks," _Medical Image Analysis_, vol. 35, pp. 18–31, 2017.

[@pereira2016]: S. Pereira, A. Pinto, V. Alves, and C. A. Silva, "Brain tumor segmentation using convolutional neural networks in MRI images," _IEEE Transactions on Medical Imaging_, vol. 35, no. 5, pp. 1240–1251, 2016.

[@bhatt2022]: D. Bhatt et al., "Brain tumor detection using YOLOv5," in _Proc. International Conference on Advances in Computing and Data Sciences_, 2022.

[@ronneberger2015]: O. Ronneberger, P. Fischer, and T. Brox, "U-Net: Convolutional networks for biomedical image segmentation," in _Proc. MICCAI_, 2015, pp. 234–241.

[@tan2019]: M. Tan and Q. V. Le, "EfficientNet: Rethinking model scaling for convolutional neural networks," in _Proc. ICML_, 2019.

[@medgemma2024]: Google DeepMind, "MedGemma: A family of models for medical imaging and text understanding," Technical Report, 2024.

[@jocher2023]: G. Jocher et al., "Ultralytics YOLOv8," [Online]. Available: https://github.com/ultralytics/ultralytics, 2023.

[@menze2015]: B. H. Menze et al., "The multimodal brain tumor image segmentation benchmark (BRATS)," _IEEE Transactions on Medical Imaging_, vol. 34, no. 10, pp. 1993–2024, 2015.

[@zhou2020]: Z. Zhou, M. M. R. Siddiquee, N. Tajbakhsh, and J. Liang, "UNet++: A nested U-Net architecture for medical image segmentation," _IEEE Transactions on Medical Imaging_, vol. 39, no. 6, pp. 1856–1867, 2020.

[@he2016]: K. He, X. Zhang, S. Ren, and J. Sun, "Deep residual learning for image recognition," in _Proc. IEEE CVPR_, Las Vegas, NV, USA, 2016, pp. 770–778.

[@vaswani2017]: A. Vaswani et al., "Attention is all you need," in _Proc. Advances in Neural Information Processing Systems (NeurIPS)_, vol. 30, 2017, pp. 5998–6008.

[@dosovitskiy2021]: A. Dosovitskiy et al., "An image is worth 16x16 words: Transformers for image recognition at scale," in _Proc. International Conference on Learning Representations (ICLR)_, 2021.

[@chen2021]: J. Chen et al., "TransUNet: Transformers make strong encoders for medical image segmentation," _arXiv preprint arXiv:2102.04306_, 2021.

[@siddique2021]: N. Siddique, S. Paheding, C. P. Elkin, and V. Devabhaktuni, "U-Net and its variants for medical image segmentation: A review of theory and applications," _IEEE Access_, vol. 9, pp. 82031–82057, 2021.

[@bakas2017]: S. Bakas et al., "Advancing the Cancer Genome Atlas glioma MRI collections with expert segmentation labels," _Scientific Data_, vol. 4, p. 170117, 2017.

[@kingma2015]: D. Kingma and J. Ba, "Adam: A method for stochastic optimization," in _Proc. International Conference on Learning Representations (ICLR)_, San Diego, CA, USA, 2015.
