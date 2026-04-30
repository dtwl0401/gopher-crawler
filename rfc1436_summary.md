- is a TCP connection
- servers listen on port 70
- client can send the server a selector(line of text, can be empty)
- server responds with block of text
- terminated by period on a line by itself 
- closes -> meaning one-shot
- servers return either directory lists or documents
- each item in directory identified by:
	1. kind of object file, its type
	2. user-visible name to browse and select from listings
	3. opague selector string, pathname used by host to contact to obtain item
	4. IP port number where server process listens for connections
- client locate and retrieve by providing:
	1. selector
	2. hostname
	3. port
- client submit query to a search server, sends:
	1. selector string
	2. list of words to match
- can use Telnet to simulate cleint requests and server responses
- empty line = list what you have
- first char on each line describes document, directory or search server
	- 0: file
	- 1: directory
	- 2: CSO nameserver, special server
	- 3: Error
	- 4: BinHexed Macintosh file
	- 5: DOS Binary archive, client must read till TCP connection closes
	- 6: Unix uuencoded(bin-to-text) file
	- 7: search server
	- 8: text-based telnet session
	- 9: bin file, client must read till TCP connection closes
	- +: redundant server
	- T: points to a text-based tn3270 server
	- g: GIF file
	- I: some kind of image file, cleint decides how to display
- succeeding string up to tab is user display string
- user display string is for user to use to select the document/directory
- example format:
[type of file-1 char][user display string][domain name of hosts having this document][port to connect to]
- CRLF denotes end of item
- directories presented with ellipses, files do not
- client can ignore types that are not a core item
- retrieval string might be a path to file or directory
- server uses the string up to but not including CRLF and/or TAB, whichever comes first