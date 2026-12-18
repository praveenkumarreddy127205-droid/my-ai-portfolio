PROJECT OVERVIEW
AI PORTFOLIO – WEATHER REPORT & FARM ADVISORY

1. INTRODUCTION
This project is an AI portfolio that demonstrates practical uses of artificial intelligence, prompt engineering, Python-based AI coding, and productivity automation. Its main mini-project is called “Weather Report & Farm Advisory”. It analyses historical daily weather data and presents weather summaries and general farm-related advisories in a simple Streamlit web application.

2. MAIN PROJECT: WEATHER REPORT & FARM ADVISORY
The purpose of the application is to help users, especially farmers, understand past weather conditions for a selected location and date range. Instead of presenting raw weather records only, the application displays summaries, charts, important weather indicators, and AI-generated explanations.

3. PROBLEM STATEMENT
Daily weather datasets can contain many records, making it difficult for users to quickly identify important patterns such as high temperatures, heavy rainfall, missing readings, and changes in weekly conditions. The project provides an easy-to-use interface to explore this historical information and generate short, understandable text summaries and general advisories.

4. DATASET
The project includes a synthetic weather dataset generated using Python. It contains records for four Tamil Nadu locations:
- Chennai
- Coimbatore
- Madurai
- Thanjavur

The dataset covers 75 calendar days beginning on 1 May 2025. The fields include date, location, maximum temperature, minimum temperature, rainfall, humidity, and wind speed. The data generator deliberately includes missing dates, high-temperature days, heavy-rain days, and an extreme rainfall value so that the application can demonstrate data-quality and edge-case handling. The dataset is synthetic and should not be treated as actual measured weather data.

5. HOW THE APPLICATION WORKS
- The user selects the sample dataset or uploads a weather_daily.csv file.
- The application checks the required columns and converts dates and numerical fields into suitable formats.
- Invalid dates, blank locations, duplicate location/date records, and non-numeric values are handled with warnings or cleaning steps.
- The user selects a location and date range.
- The application calculates weather indicators and prepares weekly summaries.
- Results are displayed through metric cards, tables, and charts.
- The user can request an AI-generated weekly summary, day-wise advisories, and regional-language translations.

6. MAIN FEATURES
A. Weather data analysis
The application displays the total number of days in the selected range, days with readings, heavy-rain days, and heat days.

B. Weekly weather summary
Weather readings are grouped by weeks starting on Monday. The application calculates weekly temperature averages, total rainfall, average humidity, maximum wind speed, and counts of heavy-rain and heat days.

C. Charts and visualisation
Line charts show maximum and minimum temperatures. Rainfall is displayed using a bar chart. Heat and heavy-rain days are highlighted, and a separate table lists flagged days.

D. AI-generated weekly summary
The application sends the weekly summary data to the AI model and asks it to produce a short plain-text explanation. The summary is restricted to the historical data supplied to the model.

E. Day-wise farm advisory
The AI generates short advisory text for irrigation, spraying conditions, and outdoor work for each supplied date. The output is requested in a structured JSON format and checked against the dates in the selected dataset.

F. Regional-language translation
The generated advisory can be translated into a selected Indian language. The available choices in the code are Tamil, Hindi, Telugu, Kannada, Malayalam, Marathi, and Bengali. The translation process is designed to preserve the original dates and JSON structure.

G. Download options
Users can download the weekly report as a text file, the English advisory as a CSV file, and the translated advisory as a text file.

7. TECHNOLOGIES USED
- Python: application logic and data processing.
- Streamlit: interactive web application interface.
- Pandas: reading, cleaning, grouping, and analysing weather data.
- Groq API: connection to the language model.
- openai/gpt-oss-20b via Groq: model specified in the project prompts.
- CSV: storage and exchange of weather records.
- JSON: structured input and output for AI advisory and translation tasks.

8. AI WORKFLOW
The application uses three main AI prompt workflows:
1. Weekly summary: receives weekly historical statistics and returns a short plain-text summary.
2. Day-wise advisory: receives daily weather readings and returns irrigation, spraying, and outdoor-work text in JSON format.
3. Translation: translates advisory text while retaining the same dates, keys, order, and structure.

An important design choice is that Pandas calculates the numerical values, counts, flags, and weekly tables. The AI is used to write and translate explanatory text rather than calculate the official weather statistics.

9. DATA VALIDATION AND RESPONSIBLE AI
The project includes checks to improve reliability:
- Missing readings are identified rather than silently filled with guessed values.
- Duplicate location/date records are removed, keeping the first record.
- Heavy rain is flagged when rainfall is greater than 64.5 mm.
- Heat is flagged when maximum temperature is greater than 40°C.
- Very large rainfall or temperature values trigger a possible-data-error warning.
- AI advisory dates are checked against the dates supplied to the model.
- Translation dates and required fields are checked.
- The prompts prohibit forecasts and future predictions because the application is intended for historical analysis only.
- Advisory text is intended to remain general and must not recommend named chemicals or pesticide brands.

The application itself states that it is not an official forecast and that AI-generated text may be wrong. Any practical farming decision should be checked against reliable local information and appropriate expert guidance.

10. OTHER PORTFOLIO SECTIONS
The uploaded portfolio also contains supporting learning and demonstration work:
- Prompt Templates: four prompt-task documents and a readme file.
- AI Coding: notebooks named TEXT, sentimentanalysis, and tokenizer.
- Productivity: notebooks for email generation, presentation creation, and report generation.
- AI Mini-Project: the Weather Report & Farm Advisory Streamlit application, its data generator, prompts, sample CSV, requirements, and test log.
- Reflection: a reflection document is included in the portfolio.

The filenames indicate the topics covered by these sections; the portfolio files do not provide enough completed written descriptions to explain every individual notebook or prompt task in further detail.

11. HOW TO RUN THE MAIN APPLICATION
1. Install the packages listed in requirements.txt.
2. Run generate_data.py to create the sample weather dataset if needed.
3. Add a valid GROQ_API_KEY through Streamlit secrets or an environment file.
4. Run the application using: streamlit run app.py
5. Select “Use sample data” or upload a compatible weather_daily.csv file.
6. Choose a location and date range, then explore the analysis and AI features.

12. CONCLUSION
This AI portfolio demonstrates how prompt engineering, Python, data analysis, and generative AI can be combined in practical applications. The main Weather Report & Farm Advisory project turns historical weather records into visual reports, weekly summaries, general day-wise advisories, and regional-language translations. It also demonstrates data cleaning, validation, structured AI responses, and responsible use of AI by separating numerical calculations from AI-generated explanations.

PROJECT NOTE
The included weather dataset is synthetic. The test-log file contains test cases marked as pending, so the uploaded project does not establish that all tests have been completed or passed.

