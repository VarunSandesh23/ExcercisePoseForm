# Function to summarize exercise form feedback based on detected issues
def summarize(issues):
    # Check if any issue contains positive feedback keywords ("Good" or "Correct")
    # If found, the form is considered correct; otherwise, it needs improvement
    if any(word in i for i in issues for word in ["Good", "Correct"]):
        # Return a positive status message along with the list of issues
        return "Correct Form", issues
    # Return a negative status message if no positive keywords were found
    return "Needs Improvement", issues
