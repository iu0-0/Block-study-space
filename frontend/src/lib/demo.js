// Sample data for Demo Space (in-memory only — nothing is persisted).
export const DEMO_DOC = {
  id: 'demo-ml',
  name: 'Demo: Machine Learning Basics.pdf',
  status: 'ready',
  demo: true,
}

export const DEMO_TODOS = [
  { id: 1, title: 'Review supervised learning', done: true },
  { id: 2, title: 'Try Study Buddy demo chat', done: false },
  { id: 3, title: 'Test the Pomodoro timer', done: false },
]

export const DEMO_NOTES = [
  'Welcome to Demo Space!',
  'Your notes, tasks, and chat here stay only in this tab and are not saved.',
  'Sign in or create an account anytime to back up your study progress.',
].join('\n')

export const DEMO_QUIZ = [
  {
    question: 'Which type of learning uses labeled input-output pairs?',
    options: ['Supervised learning', 'Unsupervised learning', 'Reinforcement learning', 'Dimensionality reduction'],
    answer: 0,
    explanation: 'Supervised learning trains a model on examples where the correct output label is already known.',
  },
  {
    question: 'What happens when a model overfits the training data?',
    options: [
      'It performs poorly on both training and test data',
      'It learns training noise and performs poorly on unseen data',
      'It stops updating weights immediately',
      'It requires no validation set',
    ],
    answer: 1,
    explanation: 'Overfitting happens when a model memorizes details/noise in the training set instead of generalizing.',
  },
  {
    question: 'Which algorithm updates parameters in the direction that lowers loss?',
    options: ['K-means clustering', 'Gradient descent', 'Principal Component Analysis', 'One-hot encoding'],
    answer: 1,
    explanation: 'Gradient descent moves weights opposite the gradient of the loss function to minimize error.',
  },
  {
    question: 'Why do we split data into training and test sets?',
    options: [
      'To double the size of the dataset',
      'To measure how well the model generalizes to unseen data',
      'To eliminate all features',
      'To avoid choosing a model',
    ],
    answer: 1,
    explanation: 'Evaluating on held-out test data checks whether the model learned general patterns rather than memorizing.',
  },
]

export const DEMO_FLASHCARDS = [
  {
    front: 'What is supervised learning?',
    back: 'Training a model on labeled data (input-output pairs) to predict outcomes for new inputs.',
  },
  {
    front: 'What is overfitting?',
    back: 'When a model fits training data too closely—including noise—so it performs poorly on new data.',
  },
  {
    front: 'What is underfitting?',
    back: 'When a model is too simple to capture the underlying pattern, causing high error on training and test data.',
  },
  {
    front: 'What does gradient descent do?',
    back: 'Iteratively adjusts model parameters in the opposite direction of the loss gradient to reduce error.',
  },
  {
    front: 'Why use a train/test split?',
    back: 'To evaluate how well a trained model generalizes to data it has never seen before.',
  },
]

export function demoAnswer(question, history = []) {
  const q = question.toLowerCase()
  const actions = []

  if (q.includes('add task') || q.includes('add todo') || q.includes('to-do')) {
    const title = question.replace(/^(please\s+)?add\s+(a\s+)?(task|todo|to-do)\s*/i, '').trim() || 'Revise ML basics'
    actions.push({ name: 'add_todo', value: title })
    return { text: `Added to your demo to-do list: "${title}".`, pages: [], actions }
  }
  if (q.includes('start timer') || q.includes('pomodoro')) {
    actions.push({ name: 'start_timer', value: '' })
    return { text: 'Focus timer started! (Demo sessions are not saved.)', pages: [], actions }
  }
  if (q.includes('make a quiz') || q.includes('open quiz')) {
    actions.push({ name: 'make_quiz', value: '' })
    return { text: 'Opened the demo quiz panel with sample Machine Learning questions.', pages: [], actions }
  }
  if (q.includes('flashcard')) {
    actions.push({ name: 'make_flashcards', value: '' })
    return { text: 'Opened the demo flashcards panel.', pages: [], actions }
  }
  if (q.includes('save note') || q.includes('add note')) {
    const note = question.replace(/^(please\s+)?(save|add)\s+(a\s+)?note\s*:?\s*/i, '').trim() || 'Review overfitting vs underfitting'
    actions.push({ name: 'save_note', value: note })
    return { text: 'Saved that to your in-memory demo notes.', pages: [], actions }
  }

  if (q.includes('example')) {
    const lastTopic = [...history].reverse().find((m) => m.role === 'user' && !m.text.toLowerCase().includes('example'))
    const heading = lastTopic ? `Example related to "${lastTopic.text}":` : 'Example of supervised learning:'
    return {
      text: [
        heading,
        '',
        'Key points:',
        '- A spam filter learns from past emails labeled "spam" or "not spam". [page 1]',
        '- After training, it predicts the label for new incoming emails. [page 1]',
        '',
        'Example (Illustrative example):',
        '- Input: email text and sender features -> Output: spam probability (0 to 1). [page 2]',
        '',
        'Memory tip: Labeled examples in, predictions out = supervised learning. [page 1]',
      ].join('\n'),
      pages: [1, 2],
      actions,
    }
  }

  if (q.includes('summar') || q.includes('key point')) {
    return {
      text: [
        'Machine Learning teaches models to learn patterns from data instead of hard-coded rules. [page 1]',
        '',
        'Key points:',
        '- Supervised learning uses labeled data; unsupervised learning finds structure in unlabeled data. [page 1]',
        '- Gradient descent iteratively minimizes the loss function. [page 2]',
        '- Overfitting memorizes noise; evaluating on a test split checks generalization. [page 3]',
        '',
        'In short: Pick the right learning setup, optimize error carefully, and validate on unseen data. [page 1] [page 3]',
      ].join('\n'),
      pages: [1, 2, 3],
      actions,
    }
  }

  if (q.includes('viva')) {
    return {
      text: [
        'Common viva questions from this demo PDF:',
        '',
        'Key points:',
        '- What is the difference between supervised and unsupervised learning? [page 1]',
        '- How does gradient descent update model weights? [page 2]',
        '- What causes overfitting, and how do you detect it? [page 3]',
        '',
        'Memory tip: Keep one real-world example ready for each concept. [page 1]',
      ].join('\n'),
      pages: [1, 2, 3],
      actions,
    }
  }

  if (q.includes('simply') || q.includes('explain')) {
    return {
      text: [
        'Think of machine learning like practicing past exam papers to learn patterns for new questions. [page 1]',
        '',
        'Key points:',
        '- The model checks how wrong its guess is (loss). [page 2]',
        '- Gradient descent nudges its settings to make smaller mistakes next time. [page 2]',
        '- A separate test set proves it truly learned instead of memorizing. [page 3]',
      ].join('\n'),
      pages: [1, 2, 3],
      actions,
    }
  }

  return {
    text: [
      'This is a preview response from Demo Space based on the sample Machine Learning notes. [page 1]',
      '',
      'Key points:',
      '- Try the suggestion chips like "Summarise the key points" or "Give an example". [page 1]',
      '- Try commands like "add task revise graphs" or "start timer". [page 2]',
      '- Sign in to upload your own PDFs and get live AI answers backed up to your account.',
    ].join('\n'),
    pages: [1, 2],
    actions,
  }
}
