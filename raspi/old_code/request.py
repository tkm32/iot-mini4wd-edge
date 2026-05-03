import sys

from langchain_community.tools import RequestsGetTool
from langchain_community.utilities.requests import TextRequestsWrapper

# 検索キーワードを取得 (引数から)
url = sys.argv[1]


ALLOW_DANGEROUS_REQUEST = True

tool = RequestsGetTool(
    requests_wrapper=TextRequestsWrapper(headers={}),
    allow_dangerous_requests=ALLOW_DANGEROUS_REQUEST,
)

result = tool.run(url)

print(result)
