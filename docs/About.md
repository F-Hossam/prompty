# Problem Statement
Teams modifying prompts or models lack a reliable, automated mechanism to verify whether their changes improve an AI-powered feature or introduce quality regressions before deployment.

# Target Users
Teams who are building AI-powered features

# Our Approach
Prompty enables developers to continuously evaluate LLM-powered features against golden datasets and detect quality regressions whenever prompts or models change.

# MVP features
- AI Feature Management	Register: update and manage LLM-powered features
- Prompt Management	Create: update and version prompts, including prompt templates and input variables
- Model Configuration: Configure the LLM provider, model and inference parameters
- Dataset Management: Create, import, edit and delete evaluation datasets containing inputs, expected outputs and optional evaluation context.
- Dataset Versioning: Preserve dataset versions to ensure consistent and reproducible evaluations.
- Evaluation Configuration: Select evaluation metrics, configure parameters and define quality thresholds for each AI feature.
- Evaluation Execution: Execute an AI feature against a selected dataset using a specific prompt and model configuration, and evaluate outputs using DeepEval.
- Evaluation Results: Display aggregate scores, individual test case results, actual versus expected outputs and failure reasons.

# MVP boundaries
Prompty assumes evaluation datasets are supplied externally and takes no responsibility for generating them.