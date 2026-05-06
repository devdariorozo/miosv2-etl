# pull the official base image
FROM python:3.8.10

# set work directory
WORKDIR /usr/src/app

# set environment variables
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# install dependencies
RUN pip install --upgrade pip 

COPY ./requirements.txt /usr/src/app

RUN pip install --upgrade pip

#RUN yum install java-11-openjdk-devel
#RUN apt install -y default-jdk

RUN apt-get update -y
RUN apt-get upgrade -y
#RUN apt-get install python-software-properties
#RUN add-apt-repository ppa:webupd8team/java
RUN apt install -y default-jdk


RUN pip install -r requirements.txt



EXPOSE 8000

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

