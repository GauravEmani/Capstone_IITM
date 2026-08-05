#!/bin/bash

# Run Phases 1–7
for i in {1..7}
do
  echo "🚀 Running Phase $i..."
  cd "phase$i" || exit
  pip install -r requirements.txt
  streamlit run app.py &
  cd ..
done

# Run Phase 8
echo "🐳 Running Phase 8 with Docker..."
cd phase8 || exit
pip install -r requirements.txt
docker compose up --build -d
cd ..

# Run Phase 9
echo "🐳 Running Phase 9 with Docker..."
cd phase9 || exit
pip install -r requirements.txt
docker compose up --build -d
cd ..

echo "✅ All phases started successfully!"
