# Notes: How Emotion Shapes the Behavior of LLMs and Agents (E-STEER)

Paper: arXiv 2604.00005, https://arxiv.org/abs/2604.00005

## Why the VAD representation is useful

- Most other work does not use the VAD (Valence-Arousal-Dominance) representation. It uses prompts to express different emotions, usually as discrete labels.
- This paper represents emotion on three continuous scales, so it captures more than the emotion's type:
  - **Valence:** how positive or negative the emotion is (its degree).
  - **Arousal:** how intense or activated it is.
  - **Dominance:** the sense of control associated with the emotional state.

## Limitation: the VAD dimensions are not fully independent

- The valence, arousal and dominance directions inside the model share some features, so the three dimensions are not fully independent: steering one also shifts the others slightly.
