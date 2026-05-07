'''
Run the script with either:
1. python3 crawler.py
2. python3 crawler.py <host> <port> <starting_path>
'''

# use: argv, stdout, __stdout__
import sys
# import socket library
from socket import socket, AF_INET, SOCK_STREAM
# import datetime function
from datetime import datetime
# import Queue function
from queue import Queue
# import get_terminal_size for separator
from shutil import get_terminal_size
'''
Pre-defined global variables if unchanged
First 3 can be changed when calling the function
Uses python 3.11
'''
# default host to connect to
def_host = "gopher.floodgap.com"
# default port to connect to
def_port = 70
# default starting path
def_start = ''

# default timeout at 3 seconds, also prevents infinite loading
def_timeout = 3
# default max file size accepted set at 1MB, prevents infinite input
def_maxSize = 1024000

# set of useful entries, including 'i' on top of standardised RFC1436
type_field = b'0123456789+gITi'
# types defined as files
file_types = [b'0', b'4', b'5', b'6', b'9', b'g', b'I']
# types that are not files or menus,
# but part of Gopher standards in accordance to RFC1436
other_types = [b'2', b'7', b'8', b'+', b'T']
# non-standard, class-server's standard, info type
info_type = [b'i']
# menu type
menu_type = [b'1']
# error type
error_type = [b'3']

# dictionary to keep track of all files and directory
tree = {}
# dictionary to keep track of malformed/error
invalid = {}
# dictionary to keep track of external servers
ext_server = {}


# queue for loop to know what to visit
taskQueue = Queue(0)

# Loop to handle queue's requests
def parseResponse(sel, host, port):
    # create TCP socket which Gopher server uses
    sock = socket(AF_INET, SOCK_STREAM)
    # set timeout to handle errors
    sock.settimeout(def_timeout)
    # connect to the server
    try:
        sock.connect((host, port))
    except ConnectionRefusedError:
        invalid[(sel, host, port)] = {
            'message': f'Connection Refused at {host} on port {port}'
        }
        print(f'Connection Refused at {host} on port {port}')
        return
    except ConnectionAbortedError:
        invalid[(sel, host, port)] = {
            'message': f'Connection Aborted at {host} on port {port}'
        }
        print(f'Connection Aborted at {host} on port {port}')
        return
    except ConnectionResetError:
        invalid[(sel, host, port)] = {
            'message': f'Connection Resetted at {host} on port {port}'
        }
        print(f'Connection Resetted at {host} on port {port}')
        return
    except TimeoutError:
        invalid[(sel, host, port)] = {
            'message': f'Connection Timeout at {host} on port {port}'
        }
        print(f'Connection Timeout at {host} on port {port}')
        return
    except OSError:
        invalid[(sel, host, port)] = {
            'message': f'OS Error at {host} on port {port}'
        }
        print(f'OS Error at {host} on port {port}')
        return

    # intro message
    print(f"connected to {host} on port {port} at time and date {datetime.now()}")

    # read file as bytes
    in_file = sock.makefile("rb")

    # DEBUG: allow user to input selector
    # try:
    #     line = input()
    # except EOFError:
    #     os.exit()

    # selector will be the one to visit
    print("Request Sent:" + sel)
    # send 'line' request to server at 'sock'
    # write using bytes
    # Windows changes '\n' to '\r\n', using ASCII hex values instead
    sock.sendall(sel.encode('utf-8') + b'\r\n')

    # store reply in file
    reply = in_file.read()
    # size of the file/directory
    # print('Bytes received:', len(reply))

    # DEBUG: check responses from server
    # print("Received:\n" + reply.decode('utf-8'))
    # DEBUG: print reply in bytes
    # print(bytes(reply))
    # finished reading, flush for next request
    in_file.flush()

    # close socket
    sock.close()

    return reply

'''
filterResponse will split the individual lines into 5 elements for passing
also removes malformed responses(less than 4 elements etc)
takes the shape of: [type][name][selector][host][port]
'''
def filterResponse(rawReply):
    # split by \r\n, returns response in rows
    splitByCRLF = rawReply.splitlines()

    # keep only relevant responses
    usefulRows = [lines 
                  for lines in splitByCRLF 
                  if lines[0:1] in type_field]

    # final cleaned up, makes a list(containing rows) of list(containing data)
    cleanData = []
    # clean up response
    for lines in usefulRows:
        # split each line by '\t' for each line
        tmp = lines.split(b'\t')
        # get the type, first char of each line
        line_type = tmp[0][0:1]
        # list to hold all formatted row
        newLine = []

        # all return lines based on RFC 1436 is to have 4 elements
        # Format: [type + name][selector][host][port]
        if len(tmp) != 4:
            invalid[tuple(tmp)] = {
                'message': "malformed entry, wrong number of fields"
            }
            continue
        else: 
            if (line_type in info_type):
                # type 'i' is just normal text, not useful
                continue
            elif (line_type in (menu_type + file_types + other_types + error_type)):
                newLine = [line_type, tmp[0][1:]] + tmp[1:]
                # add new list to list of responses
                cleanData.append(newLine)
                continue
            else:
                # not any RFC 1436 compliant types
                key = (tmp[1], tmp[2], tmp[3])
                invalid[key] = {
                        "message": f'Error: Unidentified Gopher type {line_type}'
                    }
                continue

    return cleanData

'''
adder is a function to add elements to the dictionary with helper functions
keys would be a tuple: ([selector], [host], [port])
values would depend on whether the data is direcotry, files, error or neither
'''
def adder(cleaned, host):
    for rows in cleaned:
        # if it was a menu
        if rows[0] == b'1':
            menuReader(rows, host)
        elif rows[0] in file_types:
            fileReader(rows)
        elif rows[0] == b'3':
            errorReader(rows)
        elif rows[0] in other_types:
            genericReader(rows)
        else:
            print('Error: Gopher Type not found')


'''
menuReader will handle menu requests for a Gopher server
menue have type 1 based on RFC1436
'''
def menuReader(menu, host):
    # convert bytes to respective data types
    menuSelector = menu[2].decode('utf-8')
    menuHost = menu[3].decode('utf-8')
    menuPort = menu[4].decode('utf-8').strip()

    # if port is not a numeric
    if not menuPort.isdigit():
        # malformed menu: port number not numeric
        invalid[(menuSelector, menuHost, menuPort)] = {
            'message': 'Error: Menu\'s port is not a digit'
        }
        return

    # check if external
    external = menuHost != host

    # check if valid server
    if external:
        ext_key = (menuHost, int(menuPort))
        if ext_key not in ext_server:
            up, message = serverStatus(menuSelector, menuHost, menuPort)
            ext_server[ext_key] = {
                'up': up,
                'message': message
            }
        else:
            up = ext_server[ext_key]['up']
            message = ext_server[ext_key]['message']
    else:
        up, message = True, ''

    # tuple for key with: (selector, host, port)
    key = (menuSelector, menuHost, int(menuPort))
    if key not in tree:
        # if unique key, add to tree
        tree[key] = {
            "type": b'1',
            "up": up,
            "external": external,
            "error" : message
        }
        if not external:
            # add to queue to add as well if not visited
            taskQueue.put(key)
        
'''
serverStatus detects if the server is up or not by sending the selector to the server
and checking if the server replies with anything non-Error
'''
def serverStatus(sel, host, port):
    # create TCP socket which Gopher server uses
    sock = socket(AF_INET, SOCK_STREAM)
    # connect to the server
    try:
        # connect to host(both internal and external) 
        # at port(input is bytes, convert to int)
        sock.connect((host, int(port)))

        # set to default timeout to handle errors 
        # in case external server unresponsive
        sock.settimeout(def_timeout)

        # intro message
        print(f"Request sent:{sel}")
        # send nothing(only new line) and receive reply
        sock.sendall(b'\r\n')
        data = sock.recv(def_maxSize)
        # close socket
        sock.close()

        # if no response given(len(data) == 0), might not be a Gopher server etc
        if not data:
            return (True, 'Invalid server')
        # does not end with b'.\r\n', malformed
        elif not data.endswith(b'.\r\n'):
            return (True, 'Incomplete menu')
        
        # no errors and is up
        return (True, '')
    
    except ConnectionRefusedError:
        invalid[(sel, host, port)] = {
            'message': f'Connection Refused at {host} on port {port}'
        }
        return (False, f'Connection Refused at {host} on port {port}')
    except ConnectionAbortedError:
        invalid[(sel, host, port)] = {
            'message': f'Connection Aborted at {host} on port {port}'
        }
        return (False, f'Connection Aborted at {host} on port {port}')
    except ConnectionResetError:
        invalid[(sel, host, port)] = {
            'message': f'Connection Resetted at {host} on port {port}'
        }
        return (False, f'Connection Resetted at {host} on port {port}')
    except TimeoutError:
        invalid[(sel, host, port)] = {
            'message': f'Connection Timeout at {host} on port {port}'
        }
        return (False, f'Connection Timeout at {host} on port {port}')

'''
fileReader will handle files for a Gopher server
files have numerous types based on RFC1436:
    -type 0: txt
    -type 4: Macintosh BinHex
    -type 5: PC-DOS bin
    -type 6: uuencoded
    -type 9: bin
    -type g: GIF
    -type I: image
'''
def fileReader(data):
    # file type based on Gopher standards
    file_type = data[0]
    
    # file name
    fileName = data[1]

    # relevent fields for key in dictionary
    fileSel, fileHost, filePort = data[2], data[3], int(data[4].decode().strip())

    # size of file
    size, message = sizeQuery(fileSel, fileHost, filePort)

    # key is the tuple (dataSelector, dataHost, dataPort)
    key = (fileSel, fileHost, filePort)
    tree[key] = {
        'type': file_type,
        'name': fileName,
        'size': size,
        'error': message
    }

'''
sizeQuery visits the file to determine the size of the file if valid
if selector is invalid/malformed, an error message is attached, else empty
'''
def sizeQuery(selector, host, port):
    # create TCP socket which Gopher server uses
    sock = socket(AF_INET, SOCK_STREAM)
    # connect to the server
    try:
        # connect to host(both internal and external) 
        # at port(input is bytes, convert to int)
        sock.connect((host, int(port)))
        
        # set timeout to handle errors
        sock.settimeout(def_timeout)

        # intro message
        print(f"connected to {host} on port {port} at time and date {datetime.now()}")
        # send selector and receive file
        if not selector.endswith(b'\r\n'):
            selector += b'\r\n'
        sock.send(selector)
        # set max size in case file is infinite input
        data = sock.recv(def_maxSize)
        # close socket
        sock.close()

        size = len(data)

        # potential errors - check it ends with \r\n.\r\n
        if data.endswith(b'\r\n.\r\n'):
            # text file within size limit
            # size - 3 to remove trailing b'.\r\n'
            return (size - 3, '')
        elif size > def_maxSize:
            # file size greater than max size
            return (0, 'File greater than maxsize of {bytes}'.format(bytes=def_maxSize))
        else:
            # non text file, within max size limits
            return (size, '')
    
    # if error, return size 0, and error message
    except ConnectionRefusedError:
        return (0, f'Connection Refused at {host} on port {port}')
    except ConnectionAbortedError:
        return (0, f'Connection Aborted at {host} on port {port}')
    except ConnectionResetError:
        return (0, f'Connection Resetted at {host} on port {port}')
    except TimeoutError:
        return (0, f'Connection Timeout at {host} on port {port}')
    except OSError:
        return (0, f'OS Error at {host} on port {port}')

'''
errorReader will handle requests that returned type 3
selector field is empty
'''
def errorReader(entry):
    key = (entry[2], entry[3], entry[4])
    invalid[key] = {
        'type': b'3',
        'name' : entry[1],
        'message': 'Error returned by server'
    }

'''
genericReader will handle other types of responses of types:
    -type 2: CSO Phonebook
    -type 7: Index Server
    -type 8: Telnet session connection
    -type +: duplicated server
    -type T: tn3270 telnet sessiopn
no need to visit, just keep track
'''
def genericReader(generic):
    generic_type, name, sel, host, port = generic[0], generic[1],generic[2], generic[3], generic[4]
    key = (sel, host, port)
    if not key in tree:
        tree[key] = {
            "type": generic_type,
            "name": name
        }

'''
analyseResult will work on the dictionary of known directories and files and 
return data on it
'''
def analyseResults():
    # number of Gopher dir
    # list of Gohper dir
    dirCount = 0
    print('Gopher Directories:')
    for key, value in tree.items():
        if value.get('type') == b'1':
            if key[0] == '': 
                print(f'\t Sent \'/\' to {key[1]} at port {key[2]}')
            else:
                print(f'\t Sent \'{key[0].strip()}\' to {key[1]} at port {key[2]}')
            dirCount += 1

    # number of text files
    # list all text files path
    txtCount = 0
    smallest_filled_txt = None
    print('Text Paths:')
    for key, value in tree.items():
        if value.get('type') == b'0':
            print(f'\t{key[0].decode('utf-8')} is at {key[1].decode('utf-8')} on port {key[2]}')
            txtCount += 1
            # size of smallest text file
            # get size value, default to 0 to initialise
            size = value.get('size', 0)
            # uninitialised 'size or smallest recorded > this file's size
            if size > 0 and (smallest_filled_txt is None or size < smallest_filled_txt):
                smallest_filled_txt = size
    
    # number of binary files
    # list all binary files path
    binCount = 0
    smallestBin = None
    print('Binary Paths:')
    for key, value in tree.items():
        if value.get('type') == b'9':
            print(f'\t{key[0].decode('utf-8')} is at {key[1].decode('utf-8')} on port {key[2]}')
            binCount += 1
            # size of smallest binary file
            # same as above
            size = value.get('size', 0)
            if size > 0 and (smallestBin is None or size < smallestBin):
                smallestBin = size
    
    # Type 5 based on RFC1436 is PC-DOS Binary File, probably counted
    pcBinCount = 0
    smallestPCBin = None
    print('PC-DOS Paths:')
    for key, value in tree.items():
        if value.get('type') == b'5':
            print(f'\t{key[0].decode('utf-8')} is at {key[1].decode('utf-8')} on port {key[2]}')
            pcBinCount += 1
            size = value.get('size', 0)
            if size > 0 and (smallestPCBin is None or size < smallestPCBin):
                smallestPCBin = size            

    # list external servers + 'up' status
    print('External Server(s):')
    for key, value in ext_server.items():
        if value.get('up'):
            print(f'\t Host at {key[0]} at port {key[1]} is up!')
        else:
            print(f'\t{key} is unavailable :( ')


    # list unique invalid references(Type 3)
    # list non-Type-3 errors, with 'message'
    print('Errors returned:')
    for key, value in invalid.items():
        if value.get('type') == b'3':
            print(f'\t{key} returned a defined error with {value.get('message')}')
        else:
            print(f'\t{key}:{value.get('message')}')
    
    # separate summary from paths printed
    print('=' * get_terminal_size().columns)
    print(f'Number of Gopher directories on server: {dirCount}')
    print(f'Number of simple Text files: {txtCount}')
    print(f'Number of Binary files: {binCount}')
    print(f'Number of PC-DOS Binary files: {pcBinCount}')
    print(f'Smallest non-empty Text file is: {smallest_filled_txt} bytes')
    print(f'Smallest Binary file is : {smallestBin} bytes')
    print(f'Smallest PC-DOS Binary file is : {smallestPCBin} bytes')
    return

# main to run loop
if __name__ == "__main__":
    # start time
    start_time = datetime.now()

    # help menu
    if len(sys.argv) > 1 and (sys.argv[1] == '-h' or sys.argv[1] == '--h'):
        print(f'Usage: python3 {sys.argv[0]} <host> <port> <starting path>')
        exit()
        
    # if a host is given
    host = sys.argv[1] if len(sys.argv) >= 2 else def_host
    # if a port is given
    port = sys.argv[2] if len(sys.argv) >= 3 else def_port
    # if no start directory to detemrine
    start = sys.argv[3] if len(sys.argv) >= 4 else def_start

    # initial query with start menu
    taskQueue.put((start, host, int(port)))
    # start crawler
    # for each menu
    while not taskQueue.empty():
        cSelector, cHost, cPort = taskQueue.get()
        raw = parseResponse(cSelector, cHost, int(cPort))
        if raw is None:
            continue
    
        # format responses for use
        cleanResp = filterResponse(raw)

        # add elements into dictionary, consider host used to check for external
        adder(cleanResp, host)

    # End crawling
    print('=' * get_terminal_size().columns)
    print("Crawler finished, publishing result...")
    # analyse and print results from crawling
    analyseResults()
    # store results
    with open('output.txt', 'w') as f:
        sys.stdout = f
        analyseResults()
        sys.stdout = sys.__stdout__
    
    # end time
    end_time = datetime.now()
    print(f'Time taken: {end_time - start_time}')
