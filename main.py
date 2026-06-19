import os, argparse
from dotenv import load_dotenv
from google import genai
from google.genai import types
from prompts import system_prompt
from functions.call_function import available_functions, call_function

def main() -> None:
    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    if api_key is None:
        raise RuntimeError("GEMINI_API_KEY environment variable not set")

    client = genai.Client(api_key=api_key)

    parser = argparse.ArgumentParser(description="Chatbot")
    parser.add_argument("user_prompt", type=str, help="User prompt")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose output")

    args = parser.parse_args()

    messages: list[types.Content] = [
    types.Content(role="user", parts=[types.Part(text=args.user_prompt)])
]

    for i in range(20):
        response = client.models.generate_content(
            model = 'gemini-2.5-flash', 
            contents = messages,
            config = types.GenerateContentConfig(tools = [available_functions],
                                             system_instruction = system_prompt,
                                             temperature = 0),
        )
        

        
        if response.candidates is not None and len(response.candidates) > 0:
            for item in response.candidates:
                messages.append(item.content)
                    
        if not response.function_calls:
            print("No function calls in response. Response text:")
            print(response.text)
            return
        
        function_responses = []

        for function_call in response.function_calls:
            result = call_function(function_call, verbose=args.verbose)
            if result.parts is None:
                raise Exception("Function call response is missing parts")
            if result.parts[0].function_response is None:
                raise Exception("Function call response part is missing function_response")
            if result.parts[0].function_response.response is None:
                raise Exception("Function call response part is missing nested function_response")
            if args.verbose:
                print(f"Function call result: {result.parts[0].function_response.response}")
            function_responses.append(result.parts[0])

        messages.append(types.Content(role="user", parts=function_responses))

    if i == 19:
        print("Reached maximum iterations. Final response:")
        print(response.text)
        exit(1)


if __name__ == "__main__":
    main()