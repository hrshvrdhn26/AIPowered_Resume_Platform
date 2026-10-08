# AI-Powered Resume & Job Intelligence Platform

A full-stack AI application that combines Large Language Models, Retrieval-Augmented Generation (RAG), vector search, and structured resume analysis to provide an intelligent interface for resume-based conversations and job requirement analysis.

The platform is designed around a simple principle: responses related to a candidate should be grounded in the candidate's actual resume rather than generated from unsupported assumptions.

## Overview

Traditional resume applications treat a resume primarily as a static document.

This project treats it as a structured knowledge source that can be queried, retrieved, analyzed, and compared against job requirements.

The system combines:

- Resume parsing and structured information extraction
- Semantic retrieval using vector embeddings
- Context-aware LLM responses
- Resume-grounded question answering
- Job description analysis
- Skill matching and gap identification
- REST APIs for application integration
- A web-based frontend for interacting with the system

---

## Core Capabilities

### Resume Intelligence

The application extracts structured information from a resume, including:

- Personal information
- Skills
- Education
- Experience
- Projects
- Certifications

This structured representation acts as the primary source of information for downstream AI operations.

### Resume-Grounded Q&A

Users can ask questions about the candidate's background and receive responses based on the information available in the resume.

The system is designed to avoid fabricating information when the requested information is not available.

### Semantic Retrieval

Resume information and relevant content are represented using dense vector embeddings.

The retrieval layer uses:

- SentenceTransformers
- Vector embeddings
- Qdrant
- Cosine similarity

This enables semantic retrieval rather than relying only on keyword matching.

### Job Description Analysis

The platform can analyze a job description and identify:

- Required skills
- Matching skills
- Missing skills
- Relevant candidate experience
- Areas where the candidate aligns with the role

This allows the same resume knowledge base to be used for role-specific analysis.

---

## System Architecture

```text
                         ┌─────────────────────┐
                         │       Frontend      │
                         │   Web Application   │
                         └──────────┬──────────┘
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │      FastAPI        │
                         │     Backend API     │
                         └──────────┬──────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    │               │               │
                    ▼               ▼               ▼
             ┌────────────┐  ┌────────────┐  ┌────────────┐
             │   Resume   │  │  Semantic  │  │    LLM     │
             │  Processing│  │ Retrieval  │  │   Layer    │
             └────────────┘  └─────┬──────┘  └─────┬──────┘
                                   │               │
                                   ▼               ▼
                             ┌────────────┐   ┌────────────┐
                             │   Qdrant   │   │    Groq    │
                             │Vector Store│   │    LLM     │
                             └────────────┘   └────────────┘
