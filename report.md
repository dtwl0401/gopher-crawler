# Intro
The crawler generally performs a 2-stage approach, first stage being crawling the server, second stage being the analysis phase where the crawler-returned results are being analysed.
The crawling phase uses a breadth first search technique, where we discover found menus before going further. This helps to prevent self-referencing menus which may lead to
duplciate accessing of the same resources, which is redundant and wastes compute resource. Before crawling each 

For the purpose of reusability and readability, some additional types such as menu_type and error_type are stored in a list, not being hardcoded so that users who are not familiar 
with the RFC 1436 documentation knows what we are looking for. 
# Problems Faced
## Issue 1: How to return counts of a certain type(Gopher menus, text files etc.)
