# Intro
The crawler generally performs a 2-stage approach, first stage being crawling the server, second stage being the analysis phase where the crawler-returned results are being analysed.
The crawling phase uses a breadth-first search technique, where we discover found menus and files before going further. This helps to prevent duplicate visits to self-referencing 
menus, which may lead to duplciate accessing of the same resources, which is redundant and wastes compute resource. Then, a function is dedicated to analysisng the results of the 
returned items populated in the first stage, providing information such as the smallest non-empty file, smallest binary file and more. 

# Design Choices
With regards to global variables, I defined the default host to be the class server, default port to be port 70, and default starting path to be empty bytes so it crawls the entire 
server. There is also a 3 seconds timeout to catch servers that are not up or takes too long to respond, which might indicate an error on the server side. I also included a max file 
size of 1MB. The code base also includes a few lists dictating the different kind of resources a Gopher server can return. As these are pre-defined, a user can easily add and remove
different type fields to suit their needs. For example, when visiting Floodgap Gopher Server, they use 'I' to denote informational lines, as compared to 'i' used by the class server.
This flexibility allows for a wide range of use case and purposes a potential user can easily adjust and change. 

As this is a breadth-first search design, I have used dictionaries to keep track of paths visited. Dictionaries will be of key-value pairs, which is a good fit for my use case which
I will further explain. The keys are usually, if no errors are returned, of the shape (selector, host, key) tuple. A tuple is preferred since it has the immutability property, so 
that the crawler will not visit repeated directories, preventing unnnecessary workload while allowing for unique references only. I included the host and port in the tuple as it is 
entirely possible that another server can have the same selector for a different set of resources, such as having ```/misc``` in server A does not mean the resources are the same in
another server B. This ensures I do not miss out on any potential duplicate selectors on different hosts and/or port. Also, as this is a dictionary, the value can take any shape and 
form, which allows for greater variability in the fields I want to keep track. This is especially prominent in the case where we have to keep track of the sizes of files, but not for
menus as it is useless. So, I can have a ```size``` field in items which are files, identified based on the type indicated by the responses, in accordance with *RFC 1436*. A queue is
employed for the purpose of building a breadth-first search style crawling, and that adding(```.put()```) and removing(```.get()```) are of time complexity O(1) for both operations, 
making it very efficient.

Each paths returned from a menu is then being passed to one of four readers, each reader function with different functionality to handle the request. For example, a menu will need to
retrieve the selector, menu, host, and if it is a external menu, we have to check whether it is up or not as well. 

We check if a server is up by making sure there is a response sent back with a empty input(sending over the bytes \r\n).

For the purpose of reusability and readability, some additional types such as menu_type and error_type are stored in a list, not being hardcoded so that users who are not familiar 
with the *RFC 1436* documentation knows what we are looking for. 
# Problems Faced
## Issue 1: How to return counts of a certain type(Gopher menus, text files etc.)

For a larger server, it would be worth it to change the code a bit more to allow for concurrency

# Improvements
As I am using a queue, Python's queue are thread-safe, so a user who wish to exploit concurrency can easily modify the program to be multi-threaded, allowing for faster discovery
of the server, should it be large. 

# Reference
https://pythoncomplexity.com/stdlib/queue/
https://docs.python.org/3/library/queue.html