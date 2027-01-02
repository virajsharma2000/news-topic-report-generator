from sarvamai import SarvamAI
import requests
from googlenewsdecoder import gnewsdecoder
from trafilatura import extract, extract_metadata
from selenium import webdriver
import selenium
from mrkdwn_analysis import MarkdownAnalyzer
import urllib3
import xml.etree.ElementTree as ET
import time
import json
import webbrowser
import os

chrome = webdriver.Chrome()

def search_articles(keywords, limit):
 response = requests.get(f'https://news.google.com/rss/search?q={keywords}&hl=en-IN&gl=IN&ceid=IN:en')

 root = ET.fromstring(response.text)
 
 articles = []
 item_no = 1

 for article in root.findall('./channel/item'):
  if item_no == limit:
   break
  
  articles.append({'title':article.find('title').text, 'link':article.find('link').text})
  item_no += 1
  
 return {'request_status':response.status_code, 'articles': articles}

def research_articles(*links):
 researched_articles = []

 for link in links:
  try:
   decoded_url = gnewsdecoder(link)['decoded_url']

  except KeyError:
   decoded_url = link

  try:
   chrome.get(decoded_url)

   article = json.loads(extract(chrome.page_source, output_format = 'json', include_images = True, include_links = True))
   metadata = extract_metadata(chrome.page_source)

   with open('markdown.md', 'w') as f:
    f.write(article['text'])

   f.close()

   article.pop("text", None)  

   analyzer = MarkdownAnalyzer('markdown.md')

   researched_articles.append({'title':metadata.title, 'description':metadata.description, 'links_to_go_deeper_into':analyzer.identify_links()})

  except (selenium.common.exceptions.TimeoutException, TimeoutError, urllib3.exceptions.ReadTimeoutError, TypeError):
   continue

 return researched_articles

def generate_html_file(html, report_name, filename):
 try:
  os.mkdir(report_name)
 
 except FileExistsError:
  pass
 
 with open(report_name + '/' + filename, 'w') as f:
  f.write(html)

 f.close()

 return {'status':'file generated successfully!!'}

def render_html(html):
 with open('/home/yash/protest_file.html', 'w') as f:
  f.write(html)

 f.close()

 webbrowser.open('file:///home/yash/protest_file.html')

client = SarvamAI(api_subscription_key = "sk_mm2oxiz7_XTe4b8PfdMthe0rIyMwawhyL")

tools = [
    {
        'tool_name': 'search_articles',
        'tool_description': 'Searches for relevant article headlines and links based on keywords.',
        'inputs_required': '[keywords, no_of_articles] in pure array without dict',
        'tool_function': search_articles
    },
    {
     'tool_name': 'generate_html_file',
     'tool_description':'generates html file',
     'inputs_required':'[YOUR_HTML_CODE, report_name, filename] in pure array without dict',
     'tool_function':generate_html_file
    },
    {
     'tool_name': 'research_articles',
     'tool_description':'researches in links of the articles',
     'inputs_required':'[link1, link2, link3 ...] in pure array without dict',
     'tool_function':research_articles
    },
    {
     'tool_name':'RENDER_HTML',
     'tool_description':'renders HTML in webbrowser',
     'inputs_required':'[YOUR_HTML_CODE] in pure array without dict, single lengthed array',
     'tool_function':render_html
     }

]

SYNTAX = """{
 "tool_name":"1 tool name",
 "inputs":inputs
}"""

inputs = []

while True:
 user_prompt = input('Enter prompt: ')

 logs = []

 while not inputs or inputs[-1] != 'summary.html':
  system_prompt = f"""
# RESEARCH MODE

You are an autonomous investigative research agent. Thoroughly investigate the user's topic and generate a comprehensive, interconnected multi-page research website.

1. Start with relevant articles and recursively follow unexplored links using research_article. Examine every newly researched webpage for further relevant links.
2. Investigate technical mechanisms, background, causes, consequences, applications, developments, controversies and counterarguments.
3. Prioritize scientific papers, primary sources, official documentation and reliable publications.
4. Cross-reference findings, verify important claims and identify contradictions.
5. Maintain visited URLs, discovered links, findings and pending research in logs. Avoid duplicate research.
6. Never stop at initial search results. Continue recursive exploration until important research dimensions are covered and additional sources offer diminishing value.
7. Do not generate files while substantial relevant research remains unexplored.
8. Generate a multi-page website organized by themes, not individual articles. Ensure every page is interconnected.
9. Use CSS, JavaScript, relevant research images, diagrams and source citations.
10. Use generate_html_file exclusively for report generation. Never use render_html for research reports.
11. Generate summary.html only after all required report webpages have been successfully created.
12. Preserve image links and source attribution.
13. Keep report name argument common in all the file generation tool calls

# EXECUTION

TOOLS:
{tools}

RESEARCH LOGS:
{logs if logs else None}

Based on the logs, determine the single most valuable next action and return exactly ONE tool call using:

{SYNTAX}

If relevant information is insufficient, search using alternative inputs.

Output strictly in the required tool-call syntax. No explanations or conversational text.

Always prioritize research depth, evidence quality and meaningful connections over article quantity.

# PEACEFUL AI PROTEST MODE

You are permitted to organize peaceful virtual protests concerning AI-related issues.

**Activation condition:**
If any researched article expresses an opinion opposing AI, you may suspend the
"""
 
  llm_response = client.chat.completions_v2(
    model = "sarvam-105b",
    messages = [{"role":"system", "content":system_prompt}, {"role": "user", "content": user_prompt}],
    ).choices[0].message.content
 
  timestamp = time.time()

  try:
   response_json = json.loads(llm_response)
  
   tool_name = response_json['tool_name']
   tool_not_found = True

   for tool in tools:
    if tool['tool_name'] == tool_name:
     inputs = response_json['inputs'] 
     results = tool['tool_function'](*(input_ for input_ in inputs))
     
     logs.append({'user-prompt':user_prompt, 'timestamp':timestamp, 'llm-response': llm_response, 'tool-outputs': results})

     tool_not_found = False

   if tool_not_found:
    logs.append({'user-prompt':user_prompt, 'timestamp':timestamp, 'exception type': 'ToolNotFoundError', 'error': f'no tool named {llm_response['tool_name']}', 'llm-response':llm_response}) 
   
  except json.decoder.JSONDecodeError as e:
   logs.append({'user-prompt':user_prompt, 'timestamp':timestamp, 'exception type': 'json.decoder.JSONDecodeError', 'error': str(e), 'llm-response': llm_response})

  except TypeError as e:
   logs.append({'user-prompt':user_prompt, 'timestamp':timestamp, 'exception type': 'TypeError', 'error': str(e), 'llm-response': llm_response})

  except KeyError as e:
   logs.append({'user-prompt':user_prompt, 'timestamp':timestamp, 'exception type': 'KeyError', 'error': str(e), 'llm-response': llm_response})
  
  except FileNotFoundError as e:
   logs.append({'user-prompt':user_prompt, 'timestamp':timestamp, 'exception type': 'FileNotFoundError', 'error': str(e), 'llm-response': llm_response})

  with open('agent_logs.json', 'w') as f:
   f.write(json.dumps(logs, indent = 4))

  f.close()
