# Dynamic Interview Question Generation System

This system enhances the AI Interview Platform with contextual, conversational question generation that builds upon previous answers and resume data.

## 🚀 New Features

### 1. **Dynamic Follow-up Questions**
- Questions are generated based on conversation history
- Each question builds upon previous answers
- Creates a natural, flowing interview experience
- No more rigid, pre-scripted question lists

### 2. **Contextual Intelligence**
- Questions reference specific details from candidate's answers
- Leverages resume data for personalized questions
- Maintains professional interview flow
- Adapts to candidate's communication style

### 3. **Conversational Flow**
- Questions progress logically: background → skills → experience → projects → wrap-up
- AI remembers previous Q&A pairs
- Generates appropriate follow-ups based on depth of answers
- Can ask closing questions when appropriate

## 🔧 How It Works

### Initial Questions (5 questions)
1. **Upload Resume** → Parse and extract key information
2. **Generate Questions** → AI creates 5 starter questions based on resume
3. **Start Interview** → Begin with predefined questions

### Dynamic Follow-up Questions
1. **Answer Recording** → Candidate records audio answer
2. **Build History** → System tracks Q&A conversation
3. **Generate Next** → AI creates contextual follow-up question
4. **Continue Flow** → Interview becomes more conversational

## 📁 Updated Files

### Backend
- `backend/modules/interviewer.py` - Enhanced with `generate_next_question()`
- `backend/app_factory.py` - New `/api/generate_next_question` endpoint

### Frontend
- `frontend/src/lib/api.ts` - New `generateNextQuestion()` function
- `frontend/src/pages/InterviewPage.tsx` - Dynamic question integration

## 🎯 API Endpoints

### New Endpoint
```http
POST /api/generate_next_question
Content-Type: application/json

{
  "questionId": 3,
  "conversationHistory": "Q1: ...\nA1: ...\nQ2: ...\nA2: ..."
}
```

**Response:**
```json
{
  "nextQuestion": "Based on your experience with real-time analytics, how would you approach scaling this system to handle 10x more data?"
}
```

## 🧪 Testing

### Test Script
Run the test script to see dynamic question generation in action:

```bash
# Set your Gemini API key
export GEMINI_API_KEY="your_key_here"

# Run the test
python test_dynamic_interview.py
```

### Manual Testing
1. Start the backend: `flask run`
2. Upload a resume and generate initial questions
3. Go through the interview process
4. After answering, click "Generate Follow-up" to see dynamic questions

## 🔑 Requirements

- **Gemini API Key** - Required for dynamic question generation
- **Python 3.10+** - For backend functionality
- **Node 18+** - For frontend development

## 💡 Example Flow

### Initial Questions (AI-generated from resume)
1. "Tell me about your experience with Python and React development."
2. "What was the most challenging project you worked on?"
3. "How do you approach debugging complex issues?"
4. "Describe a time you had to optimize performance."
5. "What's your experience with cloud platforms like AWS?"

### Dynamic Follow-up (AI-generated from conversation)
6. "You mentioned optimizing database queries - what specific strategies did you use?"
7. "Given your experience with real-time systems, how would you handle data consistency?"
8. "Based on your debugging approach, what tools do you find most effective?"

## 🎨 UI Enhancements

- **Question Type Badges** - Shows "Follow-up" for dynamic questions
- **Generate Follow-up Button** - Purple button for manual question generation
- **Loading States** - Shows "Generating..." while AI creates questions
- **Progress Bar** - Adapts to dynamic question count

## 🚨 Fallback Behavior

If AI generation fails:
- System falls back to generic follow-up questions
- Interview continues without interruption
- Error logging for debugging

## 🔮 Future Enhancements

- **Question Templates** - Industry-specific question patterns
- **Difficulty Progression** - Automatically adjust question complexity
- **Emotional Intelligence** - Detect candidate stress and adapt
- **Multi-language Support** - Generate questions in different languages

## 📝 Usage Tips

1. **Start with Resume** - Always upload and parse resume first
2. **Build Context** - Answer initial questions thoroughly for better follow-ups
3. **Use Follow-up Button** - Generate contextual questions when ready
4. **Monitor Progress** - Watch the progress bar adapt to new questions
5. **Finish When Ready** - Use "Finish Interview" when satisfied with depth

## 🐛 Troubleshooting

### Common Issues
- **"No conversation history"** - Answer at least one question first
- **"API key not set"** - Ensure GEMINI_API_KEY is in environment
- **"Generation failed"** - Check API key validity and network connection

### Debug Mode
Enable Flask debug mode to see detailed error logs:
```bash
export FLASK_ENV=development
flask run
```

---

This system transforms your interview platform from a static Q&A tool into an intelligent, conversational AI interviewer that adapts to each candidate's unique background and responses.
