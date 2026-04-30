# Intro
The crawler generally performs a 2-stage approach, first stage being crawling the server, second stage being the analysis phase where the crawler-returned results are being analysed.
The crawling phase uses a breadth-first search technique, where we discover found menus and files before going further. This helps to prevent duplicate visits to self-referencing 
menus, which may lead to duplciate accessing of the same resources, which is redundant and wastes compute resource. Then, a function is dedicated to analysisng the results of the 
returned items populated in the first stage, providing information such as the smallest non-empty file, smallest non-empty binary file and more. 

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

For the purpose of reusability and readability, some additional types such as menu_type and error_type are stored in a list, not being hardcoded into the checks so that users who 
are not familiar with the *RFC 1436* documentation knows what we are looking for, and users can also easily change the contents, as mentioned. 

As we do not need to crawl external servers, where I defined external servers to be different from the inputted crawler host, I also used a dictionary for it so that we do not 
ping the same host and port, preventing external server duplication. 

# Problems Faced

## Issue 1: How to return counts of a certain type(Gopher menus, text files etc.)
In deciding between whether to include a global counter and count as we go in the ```menuReader```, or to do it after all the crawling, I decided to do it after the crawling, since 
it is treated as a post-processing data, and it would make more sense as well. Although there might be some performance benefits to increment a global counter in ```menuReader```, 
I find it more appealing to leave it to the end for functional purposes, as it is only one line of code, and for redability purposes, ```menuReader``` itself is quite dense and a 
user can easily miss the line, making it hard to debug and change should there be a need to do so. 

## Issue 2: How to report on connection errors
I decided that I would catch specific commonly known errors to provide a more comprehensive and knowledgable error message as compared to a generic "Connection Error" which tells 
the user nothing. This helps with debugging in the event of hitting a wall in connecting to menus and servers, knowing what specifically happened, such as a connection timeout or
that the connection was refused. 

## Issue 3: Appending of '\r\n'
On a Windows machine, the default when sending a '\n' gets expanded to '\r\n' in text mode, which made it complicated when testing on a Unix-baed machine and on my own Windows
machine. Therefore, to ensure cross-platform applicability, I explicitly sent, along with the selector, the bytes '\r\n', bypassing any potential differences in how different 
systems react to special characters.

## Issue 4: Nested Tree
In the beginning, I had wanted to do a nested tree showing how the paths are related to each other, which woud be very presentable. However, considering the potential size of a 
server, it would be smarter and more efficient to use a flat tree instead, where each path is a unique key stored in the tree. This removes the time and space complexity for 
accessing deeply nested values, which would be compute intensive. 

# Improvements
1. As I am using a queue, Python's queue are thread-safe, so a user who wish to exploit concurrency can easily modify the program to be multi-threaded, allowing for faster 
discovery of the server, should it be large. 
2. Another possible improvement would be to perhaps include a retry logic. As connection issues can arise for numerous reasons, it might be worthwhile for a crawler to perhaps 
query the server thrice before determining that it is indeed down. This improves robustness in our crawler, and improves reliability should there be a momentarily network 
disconnect while crawling.
3. A nice User Interface feature would be to turn the results into a nice diagram, like printing out a tree, to visualise the server paths. This would be helpful to just see how
deep and/or wide the server is built, and helps to easily spot where to find a file/menu when needed, not having to connect to the host repeatedly. 

# Reference
Python - Access Dictioanry Items, n.d.
	https://www.w3schools.com/python/python_dictionaries_access.asp
Python Dictionaties, 2018
	https://www.w3schools.com/python/python_dictionaries.asp
Python - Dictionary Methods, n.d.
	https://www.w3schools.com/python/python_dictionaries_methods.asp
queue - A synchronizes queue class - Python 3.7.2 documentation, 2001
	https://docs.python.org/3/library/queue.html
Queue - Python Big-O: Time & Space Complexity, 2026
	https://pythoncomplexity.com/stdlib/queue/
socket - Low-level networking interface - Python 3.8.1 documentation, 2020
	https://docs.python.org/3/library/socket.html